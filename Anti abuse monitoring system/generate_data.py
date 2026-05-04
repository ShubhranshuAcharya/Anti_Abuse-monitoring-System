import pandas as pd
import numpy as np
from faker import Faker
import os
import random
from datetime import datetime, timedelta

def generate_mock_data(num_records=15000, output_path="data/sample_records.csv"):
    fake = Faker()
    Faker.seed(42)
    np.random.seed(42)
    
    os.makedirs(os.path.dirname(output_path), exist_ok=True)
    
    print(f"Generating {num_records} complex records...")
    
    event_types = ['login', 'transaction', 'message', 'report', 'profile_update']
    statuses = ['success', 'failed', 'pending']
    
    # Generate some base users and IPs to simulate repeat behavior (like abuse)
    users = [fake.uuid4() for _ in range(num_records // 10)]
    ips = [fake.ipv4() for _ in range(num_records // 20)]
    
    # Add some bad IPs that will fail logins frequently
    bad_ips = [fake.ipv4() for _ in range(50)]
    
    data = []
    start_time = datetime.now() - timedelta(days=30)
    
    for i in range(num_records):
        event_type = random.choice(event_types)
        
        # Inject intentional bad behavior
        if random.random() < 0.05:
            ip = random.choice(bad_ips)
            event_type = 'login'
            status = 'failed'
        else:
            ip = random.choice(ips) if random.random() < 0.8 else fake.ipv4()
            status = random.choices(statuses, weights=[0.8, 0.15, 0.05])[0]
            
        record = {
            'event_id': fake.uuid4(),
            'user_id': random.choice(users),
            'ip_address': ip,
            'event_type': event_type,
            'event_timestamp': start_time + timedelta(minutes=i*2 + random.randint(1, 10)),
            'device_id': fake.mac_address(),
            'country_code': fake.country_code(),
            'status': status,
            'transaction_amount': round(random.uniform(10.0, 10000.0), 2) if event_type == 'transaction' else None
        }
        
        # Inject intentional errors for data quality testing
        if random.random() < 0.01: # 1% missing event_id
            record['event_id'] = None
        if random.random() < 0.01: # 1% missing ip
            record['ip_address'] = ""
        if random.random() < 0.005 and event_type == 'transaction': # negative amount
            record['transaction_amount'] = -50.0
            
        data.append(record)
        
    df = pd.DataFrame(data)
    df.to_csv(output_path, index=False)
    print(f"Data successfully generated at {output_path}")

if __name__ == "__main__":
    generate_mock_data()
