from scripts.s3 import BUCKET, connect_s3

LOCAL = "data/raw/online_retail_ii.parquet"


def main() -> None:
    con = connect_s3()
    target = f"s3://{BUCKET}/raw/online_retail_ii.parquet"
    con.execute(f"COPY (SELECT * FROM read_parquet('{LOCAL}')) TO '{target}' (FORMAT parquet)")
    n = con.execute(f"SELECT count(*) FROM read_parquet('{target}')").fetchone()[0]
    print(f"uploaded {n:,} rows to {target}")

if __name__ == "__main__" :
    main()