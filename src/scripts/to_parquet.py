from pathlib import Path
import duckdb

LANDING = Path("data/landing")
OUT = Path("data/raw/online_retail_ii.parquet")
SHEETS = ["Year 2009-2010", "Year 2010-2011"]

DATE_EXPR = """
    COALESCE(
        TRY_CAST(InvoiceDate as TIMESTAMP),
        TIMESTAMP '1899-12-30' 
            + to_seconds(round(TRY_CAST(InvoiceDate AS DOUBLE) * 86400)::BIGINT)
    )
"""

def main() -> None:
    xlsx = next(LANDING.glob("*xlsx"))
    con = duckdb.connect()
    con.execute("INSTALL excel; LOAD excel;")

    parts = [
        f"SELECT *, '{sheet}' AS source_sheet "
        f"FROM read_xlsx('{xlsx}', sheet = '{sheet}', all_varchar = true)"
        for sheet in SHEETS
    ]
    stacked = " UNION ALL BY NAME ".join(parts)

    # Casting types is allowed in Raw. Filtering, fixing or renaming is not.
    con.execute(f"""
        CREATE TABLE raw AS
        SELECT
            Invoice::VARCHAR          AS "Invoice",
            StockCode::VARCHAR        AS "StockCode",
            Description::VARCHAR      AS "Description",
            Quantity::INTEGER         AS "Quantity",
            {DATE_EXPR}               AS "InvoiceDate",
            Price::DECIMAL(12, 2)     AS "Price",
            -- Excel stores IDs as numbers, so '13085.0' becomes '13085'. Same ID.
            TRY_CAST(TRY_CAST("Customer ID" AS DOUBLE) AS BIGINT)::VARCHAR AS "Customer ID",
            Country::VARCHAR          AS "Country",
            source_sheet,
            now()                     AS ingested_at
        FROM ({stacked})
    """)

    n_in = con.execute("SELECT count(*) FROM raw").fetchone()[0]
    OUT.parent.mkdir(parents=True, exist_ok=True)
    con.execute(f"COPY raw TO '{OUT}' (FORMAT parquet)")
    n_out = con.execute(f"SELECT count(*) FROM read_parquet('{OUT}')").fetchone()[0]

    assert n_in == n_out, f"row count changed: {n_in} -> {n_out}"
    print(f"wrote {n_out:,} rows to {OUT}")

if __name__ == "__main__":
    main()