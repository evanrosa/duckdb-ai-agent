import sys
from collections.abc import Callable

from agent.loop import ask


def run_cli(build_system_prompt: Callable[[], str]) -> None:
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    if not args:
        raise SystemExit('usage: python -m agent.v1_naive "your question" [--approve]')
    result = ask(args[0], build_system_prompt(), approve="--approve" in sys.argv)
    print(f"\n{result.answer}\n")
    print(
        f"{result.turns} turns, {len(result.sqls)} queries, "
        f"{result.input_tokens:,} in / {result.output_tokens:,} out tokens, "
        f"{result.seconds:.1f}s"
    )