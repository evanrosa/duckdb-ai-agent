# Data dictionary: UK online gift store sales

## What this data is

- Sales records from one UK-based online store that sells giftware for all occasions.
  Many of its customers are wholesalers, so orders are often large.
- Period: 1 December 2009 to 9 December 2011. December 2011 is incomplete.
  2010 is the last full calendar year.
- Currency: all prices are in pounds sterling (GBP).
- One row in clean_sales is one product line on one invoice. It is NOT one order
  and NOT one customer. An order usually has many lines.

## The two tables

- raw_sales: the data exactly as the store exported it, with every problem left in.
  Use it only for questions about the raw data itself, or about things that are
  deliberately left out of clean_sales (see gift vouchers below).
- clean_sales: raw_sales with the known problems fixed. Use it for every business
  question: revenue, orders, customers, products, returns, trends.

## Columns in clean_sales

- invoice: the invoice number. An invoice starting with "C" is a cancellation or
  return. All other invoices in clean_sales are sales.
- stock_code: the product code, always in upper case. Codes ending in a letter
  (like 85123A) are product variants and are real products.
- description: the product name, with extra spaces removed. The same stock code can
  have slightly different descriptions. Group by stock_code, not description.
- quantity: units on the line. Negative on cancellations and returns.
- price: price per unit in GBP. Always above zero in clean_sales.
- invoice_date: date and time of the invoice.
- customer_id: the customer's ID. Missing on almost a quarter of lines. A missing ID
  means the customer is unknown, not that there was no sale. Keep these lines for
  revenue, but leave them out when counting customers.
- country: the customer's country. "Unspecified" is a real value in the data and is
  counted as its own country.
- line_revenue: quantity times price. Negative on cancellations and returns, so
  summing it gives net revenue.
- is_cancellation: true when the invoice starts with "C".

## Business rules

- Revenue (net revenue): the sum of line_revenue in clean_sales for the period.
  It includes returns as negatives. It counts products only: no postage, carriage,
  fees, discounts, bank charges, manual entries or gift vouchers.
- Order: a non-cancellation invoice in clean_sales. Count distinct invoices,
  never rows.
- Order value: the total line revenue of one order, products only, no shipping.
  Measured at the time of the order, so later returns are not subtracted.
  Average order value is the average of order values across orders.
- Customer: a known customer_id with at least one non-cancellation line in
  clean_sales in the period. Someone whose only activity was a return is not a
  customer for that period.
- Return: a cancellation line for a real product. Return rate is the value of
  product returns divided by the value of product sales (non-cancellation lines)
  for the same period and filter, shown as a percentage.
- Top products: rank by net revenue (sales minus returns), grouped by stock_code.
- Monthly trends: use net revenue per calendar month.

## What clean_sales removes, and why

- Exact duplicate lines. Some lines repeat within the export, and the two source
  sheets overlap: 1 to 9 December 2010 appears in both. Each line is counted once.
- Bad-debt adjustments: invoices starting with "A". They are accounting entries,
  not sales.
- Non-product lines: postage (POST, DOT), carriage (C2), manual entries (M),
  discounts (D), samples (S), bad debt (B), CRUK commission, bank charges,
  Amazon fees, manual adjustments (ADJUST, ADJUST2), test products (TEST001,
  TEST002) and DCGSSGIRL / DCGSSBOY.
- Gift vouchers (stock codes starting with "gift\_").
- Free lines (price of zero or less).

## Known quirks in raw_sales

- Stock movements: thousands of invoices have every line priced at zero, usually
  with no customer and often a negative quantity. They are warehouse stock
  movements, not sales. They are not orders.
- Fees on cancellation invoices: Amazon fees, manual adjustments, discounts and
  bank charges often sit on "C" invoices with large negative amounts. They look
  like returns but are not.
- Gift vouchers live only in raw*sales. To measure voucher sales, use raw_sales
  stock codes starting with "gift*", count each exact duplicate line once (ignore
  the source_sheet and ingested_at columns when comparing lines), and include
  voucher refunds as negatives.
- Some stock codes appear in both upper and lower case in raw_sales. clean_sales
  stores them in upper case.
