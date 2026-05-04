import pytest
import pandas as pd
from etl import ETLPipeline

@pytest.fixture
def dummy_csv(tmp_path):
    d = tmp_path / "data"
    d.mkdir()
    p = d / "test_data.csv"
    
    # Create simple data with 1 valid and 1 invalid record
    data = """event_id,user_id,ip_address,event_type,event_timestamp,device_id,country_code,status,transaction_amount
evt1,user1,192.168.1.1,login,2023-10-01 10:00:00,dev1,US,success,
,user2,invalid_ip,transaction,2023-10-01 10:05:00,dev2,CA,failed,-50
"""
    p.write_text(data)
    return str(p)

def test_etl_pipeline_extraction(dummy_csv):
    pipeline = ETLPipeline(dummy_csv)
    df = pipeline.extract()
    assert len(df) == 2

def test_etl_pipeline_transformation(dummy_csv):
    pipeline = ETLPipeline(dummy_csv)
    df = pipeline.extract()
    valid_df, invalid_records = pipeline.transform(df)
    
    # 1 valid record, 1 invalid
    assert len(valid_df) == 1
    assert valid_df.iloc[0]['event_id'] == 'evt1'
    
    assert len(invalid_records) == 1
    # Check that multiple errors were caught for the invalid record
    errors = invalid_records[0]['error_message']
    assert "Missing critical field: event_id" in errors
    assert "Invalid IP address format" in errors
    assert "Transaction must have a positive amount" in errors
