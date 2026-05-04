import os
from etl import ETLPipeline
from generate_data import generate_mock_data
from logger import etl_logger

def main():
    db_file = "anti_abuse_ecosystem.db"
    data_file = "data/sample_records.csv"
    
    # Remove existing database to ensure a clean run for the demo
    if os.path.exists(db_file):
        os.remove(db_file)
        etl_logger.info(f"Removed existing database {db_file} for a clean run.")
        
    # Check if data exists, if not generate it
    if not os.path.exists(data_file):
        etl_logger.info("Mock data not found. Generating 15,000 complex records...")
        generate_mock_data(num_records=15000, output_path=data_file)
    
    # Initialize and run the pipeline
    pipeline = ETLPipeline(file_path=data_file)
    pipeline.run()

if __name__ == "__main__":
    main()
