CREATE OR REPLACE VIEW clean_sales AS
WITH deduped AS (
    -- trap: exact duplicate lines, inside a sheet and across the two sheets
    SELECT DISTINCT * EXCLUDE (ingested_at, source_sheet)
    FROM raw_sales
)
SELECT
    trim("Invoice")                     AS invoice,
    upper(trim("StockCode"))            AS stock_code,
    trim("Description")                 AS description,
    "Quantity"                          AS quantity,
    "Price"                             AS price,
    "InvoiceDate"                       AS invoice_date,
    trim("Customer ID")                 AS customer_id,
    trim("Country")                     AS country,
    "Quantity" * "Price"                AS line_revenue,   -- negative on cancellations
    starts_with(trim("Invoice"), 'C')   AS is_cancellation
FROM deduped
WHERE
    -- trap: bad-debt adjustments (invoice starts with A)
    NOT starts_with(trim("Invoice"), 'A')

    -- trap: lines that are not products
    AND upper(trim("StockCode")) NOT IN (
        'POST',          -- postage
        'DOT',           -- dotcom postage
        'C2',            -- carriage
        'M',             -- manual entry (also catches lowercase m)
        'D',             -- discount
        'S',             -- samples
        'B',             -- adjust bad debt
        'CRUK',          -- CRUK commission
        'BANK CHARGES',  -- bank charges
        'AMAZONFEE',     -- Amazon fee
        'ADJUST',        -- manual adjustment
        'ADJUST2',       -- manual adjustment
        'TEST001',       -- test product
        'TEST002',       -- test product
        'DCGSSGIRL',     -- description just says "update", not a sellable product
        'DCGSSBOY'       -- description just says "update", not a sellable product
    )
    -- PADS is kept on purpose: it looks like a real product with a tiny price.

    -- trap: gift vouchers are not product revenue until someone spends them
    AND NOT starts_with(lower(trim("StockCode")), 'gift_')

    -- trap: free or negative-price lines add rows but no real revenue
    AND "Price" > 0;