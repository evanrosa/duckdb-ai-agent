import threading

import duckdb

DB_PATH = "retail.duckdb"
MAX_ROWS = 50
TIMEOUT_S = 15

_con: duckdb.DuckDBPyConnection | None = None


def get_connection() -> duckdb.DuckDBPyConnection:
    """One locked-down connection for the whole run."""
    global _con
    if _con is None:
        _con = duckdb.connect(DB_PATH, read_only=True)        # guardrail 1: no writes
        _con.execute("SET enable_external_access = false")     # guardrail 2: no files, S3 or http
    return _con


def format_table(cols: list[str], rows: list[tuple]) -> str:
    lines = [" | ".join(cols)]
    lines += [" | ".join("NULL" if v is None else str(v) for v in row) for row in rows]
    return "\n".join(lines)


def run_sql(query: str) -> str:
    con = get_connection()
    timer = threading.Timer(TIMEOUT_S, con.interrupt)         # guardrail 4: timeout
    timer.start()
    try:
        cursor = con.execute(query)
        cols = [d[0] for d in cursor.description] if cursor.description else []
        rows = cursor.fetchmany(MAX_ROWS + 1)                  # guardrail 3: row cap
    except duckdb.InterruptException:
        return f"ERROR: query took longer than {TIMEOUT_S}s and was stopped"
    except duckdb.Error as e:
        return f"ERROR: {e}"                                   # guardrail 5: model reads it
    finally:
        timer.cancel()

    if not cols:
        return "OK (no rows returned)"
    truncated = len(rows) > MAX_ROWS
    text = format_table(cols, rows[:MAX_ROWS])
    if truncated:
        text += f"\n(showing {MAX_ROWS} rows; more exist. Aggregate or add LIMIT.)"
    return text


RUN_SQL_TOOL = {
    "name": "run_sql",
    "description": (
        "Run one SQL query against a read-only DuckDB database and get the result "
        f"as text. Returns at most {MAX_ROWS} rows. Use DuckDB SQL syntax."
    ),
    "input_schema": {
        "type": "object",
        "properties": {
            "query": {"type": "string", "description": "A single DuckDB SQL query."}
        },
        "required": ["query"],
    },
}