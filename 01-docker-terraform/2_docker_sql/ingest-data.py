import pandas as pd
from sqlalchemy import create_engine
from time import time
import pyarrow.parquet as pq
import argparse
import os

def Main(params):

    user = params.user
    password = params.password
    host = params.host
    port = params.port
    db = params.db
    table_name = params.table_name
    url = params.url

    # Extract filename from URL
    filename = url.split('/')[-1]
    
    # Download the file
    print(f"Downloading {url}...")
    os.system(f"wget {url} -O {filename}")

    # Read a small sample to get schema
    yellow_df = pd.read_parquet(filename)
    engine = create_engine(f'postgresql://{user}:{password}@{host}:{port}/{db}')
    engine.connect()
    print("Connected to the database")

    print(pd.io.sql.get_schema(yellow_df, name=table_name, con=engine))

    # Create table with schema (no data)
    yellow_df.head(0).to_sql(name=table_name, con=engine, if_exists='replace')

    # Read the local parquet file as a pyarrow table
    parquet_file = pq.ParquetFile(filename)

    # Define batch size
    batch_size = 100000

    # Process the file in batches
    print(f"Starting to insert data in batches of {batch_size}...")
    for batch in parquet_file.iter_batches(batch_size=batch_size):
        t_start = time()
        
        # Convert batch to pandas DataFrame
        chunk = batch.to_pandas()
        
        # Insert into database
        chunk.to_sql(name=table_name, con=engine, if_exists='append')
        
        t_end = time()
        print(f"Inserted {len(chunk)} rows. Time taken: {t_end - t_start:.2f} seconds")
    
    print("Data ingestion completed!")

if __name__ == '__main__':
    parser = argparse.ArgumentParser(description='Ingest data into Postgres')
    parser.add_argument('--user', required=True, help='user name for postgres')
    parser.add_argument('--password', required=True, help='password for postgres')
    parser.add_argument('--host', required=True, help='host for postgres')
    parser.add_argument('--port', required=True, help='port for postgres')
    parser.add_argument('--db', required=True, help='database name for postgres')
    parser.add_argument('--table_name', required=True, help='name of the table where we will write the results to')
    parser.add_argument('--url', required=True, help='url of the parquet file')
    args = parser.parse_args()
    Main(args)