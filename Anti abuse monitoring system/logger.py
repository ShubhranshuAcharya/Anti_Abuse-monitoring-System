import logging
import os
from datetime import datetime

def setup_logger(name="ETL_Logger", log_file=None):
    """Sets up an automated logging mechanism."""
    logger = logging.getLogger(name)
    logger.setLevel(logging.DEBUG)

    if logger.hasHandlers():
        logger.handlers.clear()

    formatter = logging.Formatter(
        '%(asctime)s - %(name)s - %(levelname)s - %(message)s'
    )

    # Console Handler
    ch = logging.StreamHandler()
    ch.setLevel(logging.INFO)
    ch.setFormatter(formatter)
    logger.addHandler(ch)

    # File Handler
    if log_file:
        os.makedirs(os.path.dirname(log_file), exist_ok=True)
        fh = logging.FileHandler(log_file)
        fh.setLevel(logging.DEBUG)
        fh.setFormatter(formatter)
        logger.addHandler(fh)

    return logger

# Default logger instance
log_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'logs')
current_time = datetime.now().strftime("%Y%m%d_%H%M%S")
etl_logger = setup_logger("AntiAbuseETL", os.path.join(log_dir, f"etl_run_{current_time}.log"))
