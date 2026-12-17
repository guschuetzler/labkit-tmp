"""Check the judge against your own labels (Lab 8).

    uv run -m evals.judge_check                      # newest run
    uv run -m evals.judge_check traces/20270318-101500

Before you trust a model to grade, grade ten replies yourself in
evals/hand_labels.csv and see how often the judge agrees with you.
"""

import csv
import sys
from pathlib import Path

from evals.judge import ROOT, newest_run

LABELS = Path(__file__).parent / "hand_labels.csv"


def main() -> None:
    run_dir = Path(sys.argv[1]) if len(sys.argv) > 1 else newest_run()
    judgments_path = run_dir / "judgments.csv"
    if not judgments_path.exists():
        raise SystemExit(f"No judgments in {run_dir.relative_to(ROOT)}. Run: uv run -m evals.judge")
    judged = {r["scenario"]: r for r in csv.DictReader(open(judgments_path, encoding="utf-8"))}
    mine = [r for r in csv.DictReader(open(LABELS, encoding="utf-8")) if r["my_verdict"].strip()]
    if len(mine) < 10:
        print(f"Only {len(mine)} hand labels so far. Label at least 10 in evals/hand_labels.csv.\n")

    agree = 0
    table = {("pass", "pass"): 0, ("pass", "fail"): 0, ("fail", "pass"): 0, ("fail", "fail"): 0}
    print(f"{'scenario':9} {'you':5} {'judge':5}")
    for row in mine:
        scenario, you = row["scenario"].strip(), row["my_verdict"].strip().lower()
        if scenario not in judged:
            print(f"{scenario:9} {you:5} (not judged in this run)")
            continue
        judge = judged[scenario]["judge_verdict"]
        same = you == judge
        agree += same
        if (you, judge) in table:
            table[(you, judge)] += 1
        print(f"{scenario:9} {you:5} {judge:5} {'' if same else '  <-- disagree: ' + judged[scenario]['judge_reason'][:90]}")

    total = sum(table.values())
    if total:
        print(f"\nAgreement: {agree}/{total} ({agree / total:.0%})")
        print(f"You pass, judge pass: {table[('pass', 'pass')]}    You pass, judge fail: {table[('pass', 'fail')]}")
        print(f"You fail, judge pass: {table[('fail', 'pass')]}    You fail, judge fail: {table[('fail', 'fail')]}")
        print("\nThe dangerous cell is 'you fail, judge pass': bad replies the judge would wave through.")


if __name__ == "__main__":
    main()
