from flask import Flask, jsonify, request
from flask_cors import CORS
from db_manager import DatabaseManager, MonitoredEvent, InvalidEvent
from data_quality import DataQualityArchitecture
import pandas as pd
import json
from datetime import datetime
import uuid

app = Flask(__name__)
CORS(app)
db = DatabaseManager(db_path="sqlite:///anti_abuse_ecosystem.db")
dq_arch = DataQualityArchitecture()

@app.route('/api/stats', methods=['GET'])
def get_stats():
    session = db.get_session()
    try:
        total_events = session.query(MonitoredEvent).count()
        flagged_events = session.query(MonitoredEvent).filter_by(is_flagged=True).count()
        invalid_events = session.query(InvalidEvent).count()
        
        recent_flagged = session.query(MonitoredEvent).filter_by(is_flagged=True).order_by(MonitoredEvent.event_timestamp.desc()).limit(15).all()
        flagged_list = [{
            'id': f.event_id,
            'type': f.event_type,
            'ip': f.ip_address,
            'reason': f.flag_reason,
            'amount': f.transaction_amount,
            'timestamp': f.event_timestamp,
            'country': f.country_code
        } for f in recent_flagged]
        
        health_score = max(0, 100 - (flagged_events / max(1, total_events)) * 100) if total_events > 0 else 100

        return jsonify({
            'total': total_events,
            'flagged': flagged_events,
            'invalid': invalid_events,
            'health_score': round(health_score, 1),
            'recent_flagged': flagged_list
        })
    except Exception as e:
        return jsonify({'error': str(e)}), 500
    finally:
        session.close()

@app.route('/api/event', methods=['POST'])
def submit_event():
    data = request.json
    
    # Auto-fill essentials if missing (unless testing missing data intentionally)
    if 'event_id' not in data or not data['event_id']:
        data['event_id'] = str(uuid.uuid4())
    if 'event_timestamp' not in data or not data['event_timestamp']:
        data['event_timestamp'] = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        
    df = pd.DataFrame([data])
    valid_df, invalid_df = dq_arch.validate_dataframe(df)
    
    session = db.get_session()
    try:
        if not invalid_df.empty:
            err_msg = invalid_df.iloc[0]['error_message']
            row_dict = invalid_df.drop(columns=['error_message']).iloc[0].where(pd.notnull(invalid_df.iloc[0]), None).to_dict()
            inv_event = InvalidEvent(
                event_id=data.get('event_id'),
                raw_data=json.dumps(row_dict, default=str),
                error_message=err_msg
            )
            session.add(inv_event)
            session.commit()
            return jsonify({"status": "invalid", "message": err_msg})
            
        if not valid_df.empty:
            valid_df['event_timestamp'] = pd.to_datetime(valid_df['event_timestamp'])
            
            # Apply real-time abuse detection using historical context from DB
            is_flagged = False
            flag_reason = ""
            
            if data.get('event_type') == 'login' and data.get('status') == 'failed':
                past_fails = session.query(MonitoredEvent).filter_by(ip_address=data.get('ip_address'), event_type='login', status='failed').count()
                if past_fails >= 5:
                    is_flagged = True
                    flag_reason = "High failure rate from IP"
                    
            if data.get('event_type') == 'transaction' and float(data.get('transaction_amount', 0)) > 5000:
                is_flagged = True
                flag_reason = "Large transaction" if not flag_reason else flag_reason + "; Large transaction"
                
            valid_df.loc[0, 'is_flagged'] = is_flagged
            valid_df.loc[0, 'flag_reason'] = flag_reason
            
            # Replace NaNs with None for SQLAlchemy
            record_dict = valid_df.where(pd.notnull(valid_df), None).iloc[0].to_dict()
            
            mon_event = MonitoredEvent(**record_dict)
            session.add(mon_event)
            session.commit()
            
            if is_flagged:
                return jsonify({"status": "flagged", "message": flag_reason})
                
            return jsonify({"status": "success", "message": "Event processed successfully."})
            
    except Exception as e:
        session.rollback()
        return jsonify({"error": str(e)}), 500
    finally:
        session.close()

if __name__ == '__main__':
    from waitress import serve
    print("Starting Production WSGI Anti-Abuse Dashboard API on port 5000...")
    serve(app, host='0.0.0.0', port=5000)
