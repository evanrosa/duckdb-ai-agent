# Eval summary: AI agent on DuckDB, with and without a data dictionary

Run date: 2026-12-07
Model: <model id printed by the eval>
Runs per question: 10
Questions: 10 (eval/questions.yaml)
Raw log: results/runs/20261207-125115.jsonl (not committed)

## Setup

Both agents use the same model, the same agent loop and the same `run_sql` tool
(read-only DuckDB, no file access, 50-row cap, 15-second timeout).
The only difference is the system prompt.

- **v1 (schema only):** the `raw_sales` table schema. What a typical tutorial gives.
- **v2 (schema plus dictionary):** the `clean_sales` and `raw_sales` schemas, plus
  `context/data_dictionary.md`, a plain English description of the data and its
  business rules. No SQL.

Each answer is compared to a true answer written and checked by hand
(`truth_sql` in eval/questions.yaml). Tolerance allows rounding only:
money and averages 0.1%, percentages 2%, counts exact.

## Score

| Question              | What it tests                            | v1         | v2          |
| --------------------- | ---------------------------------------- | ---------- | ----------- |
| revenue_2010          | Net revenue after returns                | 0/10       | 10/10       |
| unique_customers_2010 | Who counts as a customer                 | 0/10       | 10/10       |
| avg_order_value_2010  | What an order is, products only          | 0/10       | 10/10       |
| return_rate_uk_2010   | Returns vs fees on cancellation invoices | 0/10       | 10/10       |
| orders_2010           | Orders vs stock movements                | 0/10       | 10/10       |
| voucher_sales_2010    | Data kept out of the clean table         | 6/10       | 10/10       |
| country_count         | Easy lookup                              | 9/10       | 10/10       |
| top5_products_2010    | Ranking, postage removed                 | 10/10      | 10/10       |
| best_month_2010       | Ranking                                  | 10/10      | 10/10       |
| total_raw_rows        | Easy lookup                              | 10/10      | 10/10       |
| **Total**             |                                          | **45/100** | **100/100** |

v1 got 0 of 50 business-metric answers right (revenue, customers, orders,
order value, return rate). It got 39 of 40 simple lookups right.

## Typical answers

| Question             | True answer   | v1                             | v2            |
| -------------------- | ------------- | ------------------------------ | ------------- |
| Net revenue 2010     | £9,135,576.31 | £9,111,106.08 or £9,247,658.10 | £9,135,576.31 |
| Customers 2010       | 4,205         | 4,231 or 4,233                 | 4,205         |
| Orders 2010          | 19,627        | 23,039 or 23,042               | 19,627        |
| Avg order value 2010 | £477.61       | £491.80 to £493.40             | £477.61       |
| UK return rate 2010  | 2.31%         | 5.95% to 6.05%                 | 2.31%         |
| Voucher sales 2010   | £860.02       | £860.02 or £929.58             | £860.02       |

## Consistency

v2 gave one answer per question across all 10 runs.
v1 gave different answers to the same question on different runs:

- Revenue: two values, £136,552 apart. Neither is correct.
- Average order value: four values.
- Return rate: three values.
- Voucher sales: correct 6 times, refund ignored 4 times.

## Why v1 was wrong

| Metric          | v1's mistake                                                                                                          |
| --------------- | --------------------------------------------------------------------------------------------------------------------- |
| Revenue         | Kept duplicates within a sheet, bad-debt adjustments and fee lines. Errors partly cancel out                          |
| Orders          | Counted 3,045 zero-price stock-movement invoices and 367 fee-only invoices as orders                                  |
| Customers       | Counted customers with no real product purchase                                                                       |
| Avg order value | Included postage and duplicate lines                                                                                  |
| Return rate     | Counted fees and adjustments on cancellation invoices as returns. 63% of the "returned" value was not product returns |

## Speed and tokens (average per question)

|               | v1    | v2    | Change      |
| ------------- | ----- | ----- | ----------- |
| SQL queries   | 4.3   | 1.2   | 3.6x fewer  |
| Time          | 11.0s | 2.9s  | 3.8x faster |
| Input tokens  | 7,364 | 5,524 | 25% fewer   |
| Output tokens | 1,158 | 276   | 76% fewer   |

v2's prompt is larger because it includes the dictionary, but it still uses
fewer input tokens because it does not need to explore the data first.
Cost per question depends on current model pricing.

## Limits

- One dataset: UCI Online Retail II, one UK online store, 2009 to 2011.
- One model, one date. Scores can change with a different model or version.
- The dictionary and the answer key use the same business definitions.
  That is the point of the test (written definitions get followed), but it also
  means v2 was tested on questions the definitions were written for.
  A holdout set of new questions is the fair check.
- Business definitions are choices. Example: order value here excludes postage.
  A different store could define it differently.

## Reproduce

    uv sync
    uv run python -m scripts.load --local
    uv run python -m eval.run_eval 10

Dataset: Online Retail II, UCI Machine Learning Repository, CC BY 4.0.
