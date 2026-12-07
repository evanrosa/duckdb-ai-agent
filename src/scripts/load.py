import sys
import time
from pathlib import Path
import duckdb   

DB_PATH = "retail.duckdb"

def main() -> None:
    if "--local" in sys.argv:
        con = duckdb.connect(DB_PATH)
        source = "data/raw/*.parquet"
    else:
        from scripts.s3 import BUCKET, connect_s3

        con = connect_s3(DB_PATH)
        source = f"s3://{BUCKET}/raw/*.parquet"

    sql = Path("sql/load_raw.sql").read_text().format(source=source)
    start = time.perf_counter()
    con.execute(sql)
    n = con.execute("SELECT count(*) FROM raw_sales").fetchone()[0]
    print(f"loaded {n:,} rows from {source} in {time.perf_counter() - start:.1f}s")

    con.execute(Path("sql/clean_sales.sql").read_text())
    print("created view clean_sales")
    con.close()

if __name__ == "__main__":
    main()