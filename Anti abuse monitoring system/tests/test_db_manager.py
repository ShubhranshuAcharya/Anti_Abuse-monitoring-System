import pytest
import os
import sqlite3
from datetime import datetime
from sqlalchemy import text
from db_manager import DatabaseManager, MonitoredEvent, InvalidEvent

@pytest.fixture
def db_manager():
    # Use in-memory SQLite for testing to avoid disk interference
    manager = DatabaseManager(db_path="sqlite://")
    yield manager
    manager.engine.dispose()

def test_database_creation(db_manager):
    # Verify tables are created
    session = db_manager.get_session()
    result = session.execute(text('SELECT name FROM sqlite_master WHERE type="table"')).fetchall()
    table_names = [row[0] for row in result]
    assert 'monitored_events' in table_names
    assert 'invalid_events' in table_names
    session.close()

def test_bulk_insert_monitored_events(db_manager):
    records = [{
        'event_id': 'test1',
        'user_id': 'u1',
        'ip_address': '1.1.1.1',
        'event_type': 'login',
        'event_timestamp': datetime(2024, 1, 1)
    }, {
        'event_id': 'test2',
        'user_id': 'u2',
        'ip_address': '2.2.2.2',
        'event_type': 'transaction',
        'event_timestamp': datetime(2024, 1, 1)
    }]
    
    db_manager.bulk_insert(records, MonitoredEvent)
    
    session = db_manager.get_session()
    count = session.query(MonitoredEvent).count()
    assert count == 2
    session.close()

def test_bulk_insert_invalid_events(db_manager):
    records = [{
        'event_id': 'invalid1',
        'raw_data': '{"foo": "bar"}',
        'error_message': 'Missing fields'
    }]
    
    db_manager.bulk_insert(records, InvalidEvent)
    
    session = db_manager.get_session()
    count = session.query(InvalidEvent).count()
    assert count == 1
    session.close()
