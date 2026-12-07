-- Revenue waterfall for 2010: from the naive number to the clean number, one trap at a time.
-- Keep every filter here identical to sql/clean_sales.sql.
WITH
base AS (
    SELECT * EXCLUDE (ingested_at, source_sheet)
    FROM raw_sales
    WHERE year("InvoiceDate") = 2010
),
deduped AS (SELECT DISTINCT * FROM base),
no_adjust AS (
    SELECT * FROM deduped
    WHERE NOT starts_with(trim("Invoice"), 'A')
),
products AS (
    SELECT * FROM no_adjust
    WHERE upper(trim("StockCode")) NOT IN (
            'POST', 'DOT', 'C2', 'M', 'D', 'S', 'B', 'CRUK', 'BANK CHARGES',
            'AMAZONFEE', 'ADJUST', 'ADJUST2', 'TEST001', 'TEST002',
            'DCGSSGIRL', 'DCGSSBOY'
        )
      AND NOT starts_with(lower(trim("StockCode")), 'gift_')
      AND "Price" > 0
),
steps AS (
    SELECT 1 AS step, 'Naive: sum everything' AS label, sum("Quantity" * "Price") AS revenue FROM base
    UNION ALL SELECT 2, 'Remove duplicate lines', sum("Quantity" * "Price") FROM deduped
    UNION ALL SELECT 3, 'Remove bad-debt adjustments', sum("Quantity" * "Price") FROM no_adjust
    UNION ALL SELECT 4, 'Remove fees, postage, vouchers, free lines', sum("Quantity" * "Price") FROM products
)
SELECT
    label,
    round(revenue, 2) AS revenue,
    round(revenue - lag(revenue) OVER (ORDER BY step), 2) AS change
FROM steps
ORDER BY step;