import pytest
from api import app, db
from db_manager import MonitoredEvent, InvalidEvent

@pytest.fixture
def client():
    app.config['TESTING'] = True
    with app.test_client() as client:
        yield client

def test_api_stats(client):
    res = client.get('/api/stats')
    assert res.status_code == 200
    data = res.get_json()
    assert 'total' in data
    assert 'health_score' in data

def test_api_valid_event(client):
    res = client.post('/api/event', json={
        "user_id": "usr1",
        "ip_address": "1.2.3.4",
        "event_type": "login",
        "status": "success"
    })
    assert res.status_code == 200
    assert res.get_json()['status'] == 'success'

def test_api_large_transaction(client):
    res = client.post('/api/event', json={
        "user_id": "usr2",
        "ip_address": "1.2.3.5",
        "event_type": "transaction",
        "status": "success",
        "transaction_amount": 10000
    })
    assert res.status_code == 200
    assert res.get_json()['status'] == 'flagged'
    assert 'Large transaction' in res.get_json()['message']

def test_api_invalid_data(client):
    res = client.post('/api/event', json={
        "ip_address": "invalid_ip",
        "event_type": "login",
        "status": "fake_status"
    })
    assert res.status_code == 200
    assert res.get_json()['status'] == 'invalid'

def test_api_velocity_abuse(client):
    for _ in range(5):
        client.post('/api/event', json={
            "user_id": "usr3",
            "ip_address": "9.9.9.9",
            "event_type": "login",
            "status": "failed"
        })
    res = client.post('/api/event', json={
        "user_id": "usr3",
        "ip_address": "9.9.9.9",
        "event_type": "login",
        "status": "failed"
    })
    assert res.status_code == 200
    assert res.get_json()['status'] == 'flagged'
    assert 'High failure rate from IP' in res.get_json()['message']
