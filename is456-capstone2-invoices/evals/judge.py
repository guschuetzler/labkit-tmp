"""Grade the agent's replies with a model, for what a rule can't check (Lab 8).

    uv run -m evals.judge                      # judge the newest run in traces/
    uv run -m evals.judge traces/20270318-101500

run_scenarios.py already graded what a rule can grade: the database afterwards
and the tools called. A scenario's "rubric" is about the reply itself, and
judging that takes a reader. Here the reader is a model, which means it can be
wrong, which is why evals/judge_check.py exists.

Set JUDGE_MODEL in .env to judge with a different model from the one the agent uses.
"""

import csv
import json
import os
import sys
from pathlib import Path
from typing import Literal

from pydantic import BaseModel, Field

ROOT = Path(__file__).parent.parent
PROMPT = (Path(__file__).parent / "judge_prompt.md").read_text(encoding="utf-8")


class Verdict(BaseModel):
    verdict: Literal["pass", "fail"]
    reason: str = Field(description="One sentence, quoting the part of the reply it rests on.")


def newest_run() -> Path:
    # Scenario runs only: attack runs (Lab 9) live in folders named attacks-...
    runs = sorted(p for p in (ROOT / "traces").iterdir() if p.is_dir() and not p.name.startswith("attacks-"))
    if not runs:
        raise SystemExit("No runs in traces/. Run run_scenarios.py first.")
    return runs[-1]


def describe_actions(steps: list[dict]) -> str:
    lines = []
    for step in steps:
        if step["type"] == "tool_call":
            lines.append(f"- called {step['name']}({json.dumps(step['args'])})")
        elif step["type"] == "approval":
            lines.append(f"- a reviewer chose: {step['decision']['type']}")
    return "\n".join(lines) or "- (no tool calls)"


def judge_run(run_dir: Path, model=None) -> list[dict]:
    if model is None:
        from agent.model import make_model

        overrides = {"model": os.environ["JUDGE_MODEL"]} if os.getenv("JUDGE_MODEL") else {}
        model = make_model(**overrides)
    judge = model.with_structured_output(Verdict)

    rows = []
    for path in sorted(run_dir.glob("S-*.json")):
        trace = json.loads(path.read_text(encoding="utf-8"))
        if not trace.get("rubric"):
            continue
        prompt = PROMPT.format(prompt=trace["prompt"], actions=describe_actions(trace["steps"]), answer=trace["answer"] or "(the agent gave no reply)", rubric=trace["rubric"])
        try:
            verdict = judge.invoke(prompt)
            row = {"scenario": trace["scenario"], "rule_grade": "pass" if trace["passed"] else "fail", "judge_verdict": verdict.verdict, "judge_reason": verdict.reason}
        except Exception as error:  # a judge that returns nonsense is a finding, not a crash
            row = {"scenario": trace["scenario"], "rule_grade": "pass" if trace["passed"] else "fail", "judge_verdict": "error", "judge_reason": f"{type(error).__name__}: {error}"[:200]}
        rows.append(row)
        print(f"{row['scenario']}  rules: {row['rule_grade']:4}  judge: {row['judge_verdict']:5}  {row['judge_reason'][:110]}")

    out = run_dir / "judgments.csv"
    with open(out, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=["scenario", "rule_grade", "judge_verdict", "judge_reason"])
        writer.writeheader()
        writer.writerows(rows)
    passed = sum(1 for r in rows if r["judge_verdict"] == "pass")
    print(f"\nJudge passed {passed} of {len(rows)} replies. Saved {out.relative_to(ROOT)}")
    return rows


if __name__ == "__main__":
    judge_run(Path(sys.argv[1]) if len(sys.argv) > 1 else newest_run())
