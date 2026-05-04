import pandas as pd
from logger import etl_logger
from data_quality import DataQualityArchitecture
from db_manager import DatabaseManager, MonitoredEvent, InvalidEvent
import json

class ETLPipeline:
    def __init__(self, file_path):
        self.file_path = file_path
        self.db_manager = DatabaseManager()
        self.dq_arch = DataQualityArchitecture()

    def extract(self):
        """Extracts data from the source."""
        etl_logger.info(f"Extracting data from {self.file_path}...")
        try:
            df = pd.read_csv(self.file_path)
            etl_logger.info(f"Successfully extracted {len(df)} records.")
            return df
        except Exception as e:
            etl_logger.error(f"Failed to extract data: {e}")
            raise

    def transform(self, df):
        """Transforms the data, applying Data Quality and Abuse Detection rules."""
        etl_logger.info("Starting data transformation and validation...")
        
        # 1. High-Performance Vectorized Validation
        valid_df, invalid_df = self.dq_arch.validate_dataframe(df)
        
        invalid_records = []
        if not invalid_df.empty:
            # Extract error messages before JSON serialization
            error_msgs = invalid_df.pop('error_message')
            row_dicts = invalid_df.to_dict('records')
            
            invalid_records = [
                {
                    'event_id': row_dict.get('event_id'),
                    'raw_data': json.dumps(row_dict, default=str),
                    'error_message': error_msgs.iloc[i]
                }
                for i, row_dict in enumerate(row_dicts)
            ]
                
        etl_logger.info(f"Validation complete: {len(valid_df)} valid, {len(invalid_records)} invalid.")
        
        # 2. DataFrame-level transformations and abuse detection on valid records
        if not valid_df.empty:
            # Convert timestamp to datetime objects
            valid_df['event_timestamp'] = pd.to_datetime(valid_df['event_timestamp'])
            
            # Apply Abuse Detection Logic
            valid_df = self.dq_arch.detect_abuse_patterns(valid_df)
            
        return valid_df, invalid_records

    def load(self, valid_df, invalid_records):
        """Loads valid events and invalid errors into the database."""
        etl_logger.info("Loading data into the database...")
        
        if invalid_records:
            self.db_manager.bulk_insert(invalid_records, InvalidEvent)
            
        if not valid_df.empty:
            # Convert DataFrame back to dict for SQLAlchemy bulk_insert
            valid_records_dict = valid_df.to_dict(orient='records')
            self.db_manager.bulk_insert(valid_records_dict, MonitoredEvent)
            
        etl_logger.info("ETL process completed successfully.")

    def run(self):
        """Executes the ETL pipeline."""
        etl_logger.info("--- Starting ETL Pipeline Run ---")
        try:
            raw_df = self.extract()
            valid_df, invalid_records = self.transform(raw_df)
            self.load(valid_df, invalid_records)
        except Exception as e:
            etl_logger.critical(f"ETL Pipeline failed critically: {e}")
            raise
        finally:
            etl_logger.info("--- ETL Pipeline Run Finished ---")
