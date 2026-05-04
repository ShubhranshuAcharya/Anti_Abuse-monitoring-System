# Anti-Abuse Monitoring & Ecosystem Health System

A robust ETL framework designed for real-time-like monitoring of complex records (10,000+ events). It integrates automated validation, error detection, and data quality architecture to maintain ecosystem health and identify potential abuse patterns.

## Features

- **Automated Data Quality Architecture**: Validates critical fields, logic (like positive transactions), and formats.
- **Abuse Detection**: Flags suspicious activities such as high-velocity failed logins and unusually large transactions.
- **Automated Logging**: Comprehensive logging via `logger.py` for audit and debugging, saving logs automatically.
- **Error Quarantine**: Invalid records are isolated into an `invalid_events` table for investigation without breaking the pipeline.
- **SQL Alchemy ORM**: Utilizes a flexible schema with a local SQLite database, easily upgradeable to PostgreSQL.

## Technology Stack
- **Python** (Pandas, Numpy)
- **SQL** (SQLite / SQLAlchemy)
- **ETL Framework**
- **Automated Logging**

## Setup Instructions

1. Create a virtual environment (optional but recommended):
   ```bash
   python -m venv venv
   source venv/bin/activate  # On Windows: venv\\Scripts\\activate
   ```

2. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```

3. Run the pipeline:
   ```bash
   python main.py
   ```
   *Note: On the first run, `main.py` will automatically generate a mock dataset (`data/sample_records.csv`) of 15,000 records using Faker before processing.*

## Project Structure
- `main.py`: Entry point for the ETL execution.
- `etl.py`: Core ETL Pipeline orchestration (Extract, Transform, Load).
- `data_quality.py`: Validation rules and abuse detection logic.
- `db_manager.py`: Database connection and ORM models.
- `logger.py`: Configuration for automated logging system.
- `generate_data.py`: Script to generate 15k+ mock complex records simulating real user activities.
