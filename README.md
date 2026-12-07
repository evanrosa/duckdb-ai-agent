# DuckDB AI agent: schema only vs schema plus a data dictionary

A small text-to-SQL agent on DuckDB, built twice to measure one thing: how much a
written data dictionary changes the answers.

Both versions use the same model, the same agent loop and the same `run_sql` tool.
Only the system prompt differs.

- **v1** (`src/agent/v1_naive.py`): the `raw_sales` table schema. Nothing else.
- **v2** (`src/agent/v2_context.py`): the `clean_sales` and `raw_sales` schemas, plus
  [`context/data_dictionary.md`](context/data_dictionary.md), a plain-English
  description of the data and its business rules. It contains no SQL.

## Results

Model `claude-sonnet-5-5`, 10 runs per question, run on 2026-12-07.

| Question set                                   | v1     | v2      |
| ---------------------------------------------- | ------ | ------- |
| Main set, 10 questions (`eval/questions.yaml`) | 45/100 | 100/100 |
| Holdout set, 5 questions (`eval/holdout.yaml`) | 18/50  | 50/50   |

On the main set v2 also averaged 1.2 SQL queries and 2.9s per question, against
4.3 queries and 11.0s for v1.

The holdout questions were written after the dictionary was finished, and the
dictionary was not changed afterwards.

Per-question scores, typical wrong answers and the reasons v1 was wrong are in
[`results/eval_summary.md`](results/eval_summary.md). That file covers the main
set only.

## Setup

Requires Python 3.12 and [uv](https://docs.astral.sh/uv/). Run every command from
the repo root, because the paths are relative.

    uv sync

Create a `.env` file:

    ANTHROPIC_API_KEY=...
    AGENT_MODEL=claude-sonnet-5-5   # optional, this is the default

### Build the database

`data/` and `retail.duckdb` are not committed, so you build them locally.

1. Download the dataset (two Excel sheets) into `data/landing/`:

       uv run python -m scripts.downloads

2. Convert both sheets to one Parquet file in `data/raw/`. Types are cast, nothing
   is filtered or fixed:

       uv run python -m scripts.to_parquet

3. Uncomment the two lines in `sql/load_raw.sql`. They are commented out in the
   repo, and the load step fails without them.

4. Load `raw_sales` and create the `clean_sales` view in `retail.duckdb`:

       uv run python -m scripts.load --local

To load from S3 instead, set `S3_BUCKET`, `AWS_REGION` and `AWS_PROFILE` in `.env`,
run `uv run python -m scripts.upload` once, then run `scripts.load` without
`--local`.

## Ask a question

    uv run python -m agent.v2_context "How many orders did we get in 2010?"

Output:

    -- SQL (turn 1) --
    select count(distinct invoice) from clean_sales where not is_cancellation and invoice_date>='2010-01-01' and invoice_date<'2011-01-01'
    count(DISTINCT invoice)
    19627

    We got 19,627 orders in 2010. This counts distinct non-cancellation invoices in `clean_sales` with an invoice date in calendar year 2010.

    FINAL: 19627

    2 turns, 1 queries, 5,235 in / 164 out tokens, 1.9s

Use `agent.v1_naive` to ask the schema-only agent the same question.

Add `--approve` to review each query before it runs. You can accept it, edit it,
or reject it with a note that goes back to the agent.

## Run the eval

    uv run python -m eval.run_eval 10 eval/questions.yaml
    uv run python -m eval.run_eval 10 eval/holdout.yaml

The first argument is the number of runs per question. Always pass the question
file as the second argument.

Each question has a `truth_sql` written by hand. The eval runs it, runs both
agents, and compares the agent's `FINAL:` line to the true value. Tolerance allows
rounding only: money and averages 0.1%, percentages 2%, counts exact.

Every run is logged to `results/runs/<timestamp>.jsonl` (not committed) with the
answer, the SQL, the turn count, tokens and time.

## Guardrails

The agent has one tool, `run_sql` (`src/agent/tools.py`):

- The database connection is read-only.
- External access is off: no files, S3 or HTTP from inside a query.
- Results are capped at 50 rows.
- Queries are stopped after 15 seconds.
- SQL errors are returned to the model as text, so it can correct the query.

The loop (`src/agent/loop.py`) stops after 10 turns.

## Project layout

    context/data_dictionary.md   the only extra input v2 gets
    eval/                        question files and the eval runner
    results/eval_summary.md      write-up of the main eval
    sql/clean_sales.sql          the view that fixes the known data problems
    sql/waterfall.sql            2010 revenue from the naive sum to the clean number, one fix at a time
    src/agent/                   agent loop, run_sql tool, v1 and v2 prompts
    src/scripts/                 download, convert, upload and load the data

`uv run python -m scripts.ui` opens the DuckDB UI on `retail.duckdb`, read-only.

## Data

[Online Retail II](https://archive.ics.uci.edu/dataset/502/online+retail+ii), UCI
Machine Learning Repository, CC BY 4.0. Sales lines from one UK online gift store,
1 December 2009 to 9 December 2011.
