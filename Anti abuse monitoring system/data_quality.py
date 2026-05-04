import pandas as pd
from logger import etl_logger
import json

class DataQualityArchitecture:
    """
    Automated validation and error detection rules for the ecosystem records.
    """
    
    @staticmethod
    def validate_record(record):
        """
        Validates a single record against data quality rules.
        Returns (is_valid, error_message)
        """
        errors = []
        
        # 1. Null check for critical fields
        critical_fields = ['event_id', 'user_id', 'ip_address', 'event_type', 'event_timestamp']
        for field in critical_fields:
            if pd.isna(record.get(field)) or record.get(field) == "":
                errors.append(f"Missing critical field: {field}")

        # 2. IP Address Format Validation (simple regex check can be used, simplified here)
        ip = str(record.get('ip_address', ''))
        if ip and len(ip.split('.')) != 4:
            errors.append("Invalid IP address format")

        # 3. Transaction Amount Logic
        if record.get('event_type') == 'transaction':
            amount = record.get('transaction_amount')
            if pd.isna(amount) or float(amount) < 0:
                errors.append("Transaction must have a positive amount")
                
        # 4. Status Validation
        valid_statuses = ['success', 'failed', 'pending']
        if str(record.get('status')).lower() not in valid_statuses:
            errors.append(f"Invalid status: {record.get('status')}")

        if errors:
            return False, "; ".join(errors)
        return True, ""

    @staticmethod
    def validate_dataframe(df):
        """
        High-performance vectorized validation for bulk ETL processing.
        Returns valid_df, invalid_df (with 'error_message' column).
        """
        errors = pd.Series("", index=df.index)
        is_invalid = pd.Series(False, index=df.index)
        
        # 1. Null check for critical fields
        critical_fields = ['event_id', 'user_id', 'ip_address', 'event_type', 'event_timestamp']
        for field in critical_fields:
            if field not in df.columns:
                df[field] = None
            mask = df[field].isna() | (df[field] == "")
            is_invalid |= mask
            # Append error msg only where mask is True
            errors.loc[mask] = errors.loc[mask] + f"Missing critical field: {field}; "
                
        # 2. IP Address format (simplified: requires 4 parts split by dot)
        if 'ip_address' not in df.columns:
            df['ip_address'] = ""
        # Using string splitting count, which works reasonably fast
        ip_mask = df['ip_address'].astype(str).apply(lambda x: len(x.split('.')) != 4 if pd.notna(x) and x != "" else False)
        is_invalid |= ip_mask
        errors.loc[ip_mask] = errors.loc[ip_mask] + "Invalid IP address format; "
        
        # 3. Transaction Amount Logic
        if 'transaction_amount' not in df.columns:
            df['transaction_amount'] = None
        if 'event_type' not in df.columns:
            df['event_type'] = None
        tx_mask = (df['event_type'] == 'transaction') & (pd.to_numeric(df['transaction_amount'], errors='coerce').isna() | (pd.to_numeric(df['transaction_amount'], errors='coerce') < 0))
        is_invalid |= tx_mask
        errors.loc[tx_mask] = errors.loc[tx_mask] + "Transaction must have a positive amount; "
        
        # 4. Status Validation
        if 'status' not in df.columns:
            df['status'] = ""
        valid_statuses = ['success', 'failed', 'pending']
        status_mask = ~df['status'].astype(str).str.lower().isin(valid_statuses)
        is_invalid |= status_mask
        errors.loc[status_mask] = errors.loc[status_mask] + "Invalid status: " + df['status'].astype(str) + "; "
        
        valid_df = df[~is_invalid].copy()
        invalid_df = df[is_invalid].copy()
        
        # Strip trailing semi-colons
        invalid_df['error_message'] = errors[is_invalid].str.rstrip("; ")
        
        return valid_df, invalid_df

    @staticmethod
    def detect_abuse_patterns(df):
        """
        Applies logic to flag potential abuse patterns (e.g., velocity checks).
        """
        etl_logger.info("Running abuse pattern detection (velocity checks, IP anomalies)...")
        
        df['is_flagged'] = False
        df['flag_reason'] = None
        
        # Rule 1: High frequency of failed logins from same IP
        failed_logins = df[(df['event_type'] == 'login') & (df['status'] == 'failed')]
        ip_counts = failed_logins.groupby('ip_address').size()
        suspicious_ips = ip_counts[ip_counts > 5].index.tolist()
        
        mask_rule1 = df['ip_address'].isin(suspicious_ips) & (df['event_type'] == 'login')
        df.loc[mask_rule1, 'is_flagged'] = True
        df.loc[mask_rule1, 'flag_reason'] = "High failure rate from IP"

        # Rule 2: Unusually large transactions
        mask_rule2 = (df['event_type'] == 'transaction') & (df['transaction_amount'] > 5000)
        df.loc[mask_rule2, 'is_flagged'] = True
        
        # Update reason by appending
        existing_reasons = df.loc[mask_rule2, 'flag_reason'].fillna('')
        df.loc[mask_rule2, 'flag_reason'] = existing_reasons.apply(
            lambda x: "Large transaction" if x == '' else x + "; Large transaction"
        )
        
        flagged_count = df['is_flagged'].sum()
        etl_logger.info(f"Detected {flagged_count} suspicious events based on abuse rules.")
        
        return df
