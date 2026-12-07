import json
import re
import sys
import time
from datetime import datetime
from pathlib import Path

import yaml

from agent import v1_naive, v2_context
from agent.loop import MODEL, ask
from agent.tools import get_connection

N_RUNS = int(sys.argv[1]) if len(sys.argv) > 1 else 3   # 3 while building, 10 for the video
VERSIONS = {"v1": v1_naive.build_system_prompt, "v2": v2_context.build_system_prompt}
QUESTIONS = Path(sys.argv[2]) if len(sys.argv) > 2 else Path("evals/questions.yaml")
RUNS_DIR = Path("results/runs")


def load_truth(q: dict):
    rows = get_connection().execute(q["truth_sql"]).fetchall()
    if q["answer_type"] == "list":
        return [str(r[0]) for r in rows]
    return rows[0][0]


def parse_final(answer: str) -> str | None:
    matches = re.findall(r"^FINAL:\s*(.+)$", answer, flags=re.MULTILINE)
    return matches[-1].strip() if matches else None


def norm(s: str) -> str:
    return s.strip().lower()


def compare(got: str | None, want, answer_type: str, tolerance: float = 0.0) -> bool:
    if got is None:
        return False
    if answer_type == "number":
        try:
            g = float(re.sub(r"[^\d.\-]", "", got))
        except ValueError:
            return False
        w = float(want)
        return abs(g - w) <= abs(w) * tolerance if w else g == 0
    if answer_type == "list":
        # Order ignored. Change to an ordered comparison if order matters for a question.
        return {norm(x) for x in got.split(";")} == {norm(x) for x in want}
    return norm(got) == norm(str(want))


def main() -> None:
    questions = yaml.safe_load(QUESTIONS.read_text())
    truth = {q["id"]: load_truth(q) for q in questions}
    prompts = {name: build() for name, build in VERSIONS.items()}

    RUNS_DIR.mkdir(parents=True, exist_ok=True)
    out_path = RUNS_DIR / f"{datetime.now():%Y%m%d-%H%M%S}.jsonl"
    score = {(q["id"], v): 0 for q in questions for v in VERSIONS}

    with out_path.open("w") as out:
        for q in questions:
            for version, prompt in prompts.items():
                for i in range(1, N_RUNS + 1):
                    try:
                        r = ask(q["question"], prompt, verbose=False)
                        answer, err = r.answer, None
                    except Exception as e:      # an API or tool crash counts as a fail
                        r, answer, err = None, "", repr(e)
                    got = parse_final(answer)
                    passed = err is None and compare(
                        got, truth[q["id"]], q["answer_type"], q.get("tolerance", 0.0)
                    )
                    score[(q["id"], version)] += passed
                    print(f"{q['id']:<22} {version} run {i}: {'PASS' if passed else 'fail'}  got={got}")
                    out.write(json.dumps({
                        "question_id": q["id"], "version": version, "run": i,
                        "model": MODEL, "answer": answer, "got": got,
                        "truth": truth[q["id"]], "passed": passed, "error": err,
                        "sqls": r.sqls if r else [], "turns": r.turns if r else 0,
                        "input_tokens": r.input_tokens if r else 0,
                        "output_tokens": r.output_tokens if r else 0,
                        "seconds": round(r.seconds, 2) if r else 0,
                        "at": time.time(),
                    }, default=str) + "\n")

    print(f"\nmodel={MODEL}  runs per question={N_RUNS}  log={out_path}\n")
    print(f"{'question':<22} " + "  ".join(f"{v:>6}" for v in VERSIONS))
    for q in questions:
        cells = "  ".join(f"{score[(q['id'], v)]:>2}/{N_RUNS:<3}" for v in VERSIONS)
        print(f"{q['id']:<22} {cells}")
    for v in VERSIONS:
        total = sum(score[(q["id"], v)] for q in questions)
        print(f"{v} total: {total}/{N_RUNS * len(questions)}")


if __name__ == "__main__":
    main()