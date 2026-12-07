from pathlib import Path

from agent.cli import run_cli
from agent.v1_naive import ANSWER_FORMAT, describe

DICTIONARY = Path("context/data_dictionary.md")


def build_system_prompt() -> str:
    return f"""You are a data analyst. Answer the user's question by querying the
database with the run_sql tool. The database is DuckDB.

Use clean_sales for business questions. It is raw_sales with the known problems
handled. Only use raw_sales if the question is about the raw data itself.

Tables:
{describe("clean_sales")}

{describe("raw_sales")}

Data dictionary and business rules:
{DICTIONARY.read_text()}
{ANSWER_FORMAT}"""


if __name__ == "__main__":
    run_cli(build_system_prompt)