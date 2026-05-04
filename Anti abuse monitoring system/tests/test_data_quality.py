import pytest
import pandas as pd
from data_quality import DataQualityArchitecture

@pytest.fixture
def dq_arch():
    return DataQualityArchitecture()

def test_valid_record(dq_arch):
    record = {
        'event_id': 'evt1',
        'user_id': 'usr1',
        'ip_address': '192.168.1.1',
        'event_type': 'login',
        'event_timestamp': '2023-10-01 12:00:00',
        'status': 'success'
    }
    is_valid, error = dq_arch.validate_record(record)
    assert is_valid is True
    assert error == ""

def test_missing_critical_fields(dq_arch):
    record = {
        'user_id': 'usr1',
        'ip_address': '192.168.1.1',
        'event_type': 'login',
        'status': 'success'
        # Missing event_id and event_timestamp
    }
    is_valid, error = dq_arch.validate_record(record)
    assert is_valid is False
    assert "Missing critical field: event_id" in error
    assert "Missing critical field: event_timestamp" in error

def test_invalid_ip_address(dq_arch):
    record = {
        'event_id': 'evt1',
        'user_id': 'usr1',
        'ip_address': '192.168.1', # Invalid format
        'event_type': 'login',
        'event_timestamp': '2023-10-01 12:00:00',
        'status': 'success'
    }
    is_valid, error = dq_arch.validate_record(record)
    assert is_valid is False
    assert "Invalid IP address format" in error

def test_negative_transaction_amount(dq_arch):
    record = {
        'event_id': 'evt1',
        'user_id': 'usr1',
        'ip_address': '192.168.1.1',
        'event_type': 'transaction',
        'event_timestamp': '2023-10-01 12:00:00',
        'status': 'success',
        'transaction_amount': -100.50
    }
    is_valid, error = dq_arch.validate_record(record)
    assert is_valid is False
    assert "Transaction must have a positive amount" in error

def test_invalid_status(dq_arch):
    record = {
        'event_id': 'evt1',
        'user_id': 'usr1',
        'ip_address': '192.168.1.1',
        'event_type': 'login',
        'event_timestamp': '2023-10-01 12:00:00',
        'status': 'unknown_status'
    }
    is_valid, error = dq_arch.validate_record(record)
    assert is_valid is False
    assert "Invalid status: unknown_status" in error

def test_abuse_detection_velocity_check(dq_arch):
    # Simulate high velocity of failed logins from same IP
    data = []
    for i in range(6): # 6 failures from same IP
        data.append({
            'event_id': f'evt{i}',
            'user_id': 'usr1',
            'ip_address': '10.0.0.1',
            'event_type': 'login',
            'event_timestamp': '2023-10-01 12:00:00',
            'status': 'failed',
            'transaction_amount': 0.0
        })
    df = pd.DataFrame(data)
    flagged_df = dq_arch.detect_abuse_patterns(df)
    
    assert flagged_df['is_flagged'].all() == True
    assert (flagged_df['flag_reason'] == "High failure rate from IP").all() == True

def test_abuse_detection_large_transaction(dq_arch):
    data = [{
        'event_id': 'evt1',
        'user_id': 'usr1',
        'ip_address': '10.0.0.1',
        'event_type': 'transaction',
        'event_timestamp': '2023-10-01 12:00:00',
        'status': 'success',
        'transaction_amount': 6000.0 # > 5000
    }]
    df = pd.DataFrame(data)
    flagged_df = dq_arch.detect_abuse_patterns(df)
    
    assert flagged_df.iloc[0]['is_flagged'] == True
    assert "Large transaction" in flagged_df.iloc[0]['flag_reason']
