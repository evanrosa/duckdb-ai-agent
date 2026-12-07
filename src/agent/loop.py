import os 
import time
from dataclasses import dataclass, field

import anthropic
from dotenv import load_dotenv

from agent.tools import RUN_SQL_TOOL, run_sql

load_dotenv()
MODEL = os.environ.get("AGENT_MODEL", "claude-sonnet-5-5")
MAX_TURNS = 10
CYAN, DIM, RESET = "\033[36m", "\033[2m", "\033[0m"


@dataclass
class AgentResult:
    answer: str
    sqls: list[str] = field(default_factory=list)
    turns: int = 0
    input_tokens: int = 0
    output_tokens: int = 0
    seconds: float = 0.0


def approve_query(query: str) -> tuple[str | None, str | None]:
    """Human check before a query runs. Returns (query_to_run, rejection_message)."""
    choice = input(f"{DIM}Run this? [y]es / [n]o / [e]dit: {RESET}").strip().lower()
    if choice.startswith("n"):
        reason = input("Why not? (tell the agent): ").strip()
        return None, f"The user rejected this query. Their note: {reason}"
    if choice.startswith("e"):
        return input("Edited SQL: ").strip(), None
    return query, None


def ask(question: str, system_prompt: str, approve: bool = False, verbose: bool = True,
        client: anthropic.Anthropic | None = None) -> AgentResult:
    client = client or anthropic.Anthropic()          # reads ANTHROPIC_API_KEY
    messages: list[dict] = [{"role": "user", "content": question}]
    result = AgentResult(answer="")
    start = time.perf_counter()

    for turn in range(1, MAX_TURNS + 1):
        resp = client.messages.create(
            model=MODEL,
            max_tokens=2000,
            system=system_prompt,
            tools=[RUN_SQL_TOOL],
            messages=messages,
        )
        result.turns = turn
        result.input_tokens += resp.usage.input_tokens
        result.output_tokens += resp.usage.output_tokens
        messages.append({"role": "assistant", "content": resp.content})  # keep ALL blocks

        if resp.stop_reason != "tool_use":
            result.answer = "\n".join(b.text for b in resp.content if b.type == "text")
            break

        tool_results = []
        for block in resp.content:
            if block.type != "tool_use":
                continue
            query = block.input["query"]
            if verbose:
                print(f"\n{CYAN}-- SQL (turn {turn}) --\n{query}{RESET}")

            output = None
            if approve:
                query, output = approve_query(query)
            if output is None:
                result.sqls.append(query)
                output = run_sql(query)
            if verbose:
                print(f"{DIM}{output[:500]}{RESET}")

            tool_results.append(
                {"type": "tool_result", "tool_use_id": block.id, "content": output}
            )
        messages.append({"role": "user", "content": tool_results})  # ONE message, all results
    else:
        result.answer = f"ERROR: no answer after {MAX_TURNS} turns"

    result.seconds = time.perf_counter() - start
    return result