import os
import duckdb
from dotenv import load_dotenv

load_dotenv()
BUCKET = os.environ.get("S3_BUCKET")
REGION = os.environ.get("AWS_REGION")
PROFILE = os.environ.get("AWS_PROFILE")

def connect_s3(db_path: str = ":memory:") -> duckdb.DuckDBPyConnection:
    if not (BUCKET and REGION and PROFILE):
        raise SystemExit("Set S3_BUCKET, AWS_REGION and AWS_PROFILE in .env")
    con = duckdb.connect(db_path)
    con.execute("INSTALL httpfs; LOAD httpfs;")
    con.execute(f"""
        CREATE OR REPLACE SECRET s3_demo (
            TYPE s3,
            PROVIDER credential_chain,
            PROFILE '{PROFILE}',
            REGION '{REGION}'
        )
    """)
    return con