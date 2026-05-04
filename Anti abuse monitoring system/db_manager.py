from sqlalchemy import create_engine, Column, Integer, String, Float, Boolean, DateTime
from sqlalchemy.orm import declarative_base, sessionmaker
from sqlalchemy.exc import SQLAlchemyError
from logger import etl_logger
import os

Base = declarative_base()

class MonitoredEvent(Base):
    __tablename__ = 'monitored_events'

    id = Column(Integer, primary_key=True, autoincrement=True)
    event_id = Column(String, unique=True, nullable=False)
    user_id = Column(String, nullable=False)
    ip_address = Column(String, nullable=False)
    event_type = Column(String, nullable=False) # login, transaction, message, report
    event_timestamp = Column(DateTime, nullable=False)
    device_id = Column(String)
    country_code = Column(String)
    status = Column(String) # success, failed
    transaction_amount = Column(Float, nullable=True)
    is_flagged = Column(Boolean, default=False)
    flag_reason = Column(String, nullable=True)

class InvalidEvent(Base):
    __tablename__ = 'invalid_events'

    id = Column(Integer, primary_key=True, autoincrement=True)
    event_id = Column(String, nullable=True)
    raw_data = Column(String, nullable=False)
    error_message = Column(String, nullable=False)

class DatabaseManager:
    def __init__(self, db_path="sqlite:///anti_abuse_ecosystem.db"):
        self.engine = create_engine(db_path)
        self.Session = sessionmaker(bind=self.engine)
        self._create_tables()
        etl_logger.info(f"Database initialized at {db_path}")

    def _create_tables(self):
        try:
            Base.metadata.create_all(self.engine)
            etl_logger.info("Database tables created successfully.")
        except Exception as e:
            etl_logger.error(f"Failed to create tables: {e}")

    def get_session(self):
        return self.Session()

    def bulk_insert(self, records, model_class):
        session = self.get_session()
        try:
            session.bulk_insert_mappings(model_class, records)
            session.commit()
            etl_logger.info(f"Successfully inserted {len(records)} records into {model_class.__tablename__}.")
        except SQLAlchemyError as e:
            session.rollback()
            etl_logger.error(f"Bulk insert failed for {model_class.__tablename__}: {e}")
        finally:
            session.close()
