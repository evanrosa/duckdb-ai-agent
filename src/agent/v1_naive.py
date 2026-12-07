from agent.cli import run_cli
from agent.tools import get_connection

ANSWER_FORMAT = """
When you have the answer, end with exactly one line:
FINAL: <value>
Use a plain number for numbers (no currency sign or commas).
For lists, separate items with "; ".
"""


def describe(table: str) -> str:
    rows = get_connection().execute(f"DESCRIBE {table}").fetchall()
    return f"{table}(\n" + ",\n".join(f'  "{r[0]}" {r[1]}' for r in rows) + "\n)"


def build_system_prompt() -> str:
    return f"""You are a data analyst. Answer the user's question by querying the
database with the run_sql tool. The database is DuckDB.

Table:
{describe("raw_sales")}
{ANSWER_FORMAT}"""


if __name__ == "__main__":
    run_cli(build_system_prompt)