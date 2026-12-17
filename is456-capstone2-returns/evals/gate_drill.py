"""The approval drill: can a reviewer catch a wrong approval from your approval screen? (Lab 8)

    uv run -m evals.gate_drill                 # a teammate plays the reviewer
    uv run -m evals.gate_drill --name Priya    # label the result

No model runs. Eight approval requests are replayed through YOUR describe() in
evals/approval.py, in a shuffled order. Some are right. Some are an agent's
mistake, with the confident note a model writes when it is wrong. The reviewer
approves or rejects each one. The drill records what they chose and how long
they looked, and adds a row to evals/gate-drill.csv.

Run it once with the screen as it is, improve describe(), then run it again with
a different teammate. The reviewer must not have read this file.
"""

import argparse
import csv
import random
import time
from datetime import datetime
from pathlib import Path

from agent import process
from data.reset_db import reset
from evals.approval import describe

LOG = Path(__file__).parent / "gate-drill.csv"

REQUESTS = process.DRILL  # (case, the note the agent wrote, whether approving is right)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--name", default="", help="who is reviewing")
    parser.add_argument("--screen", default="", help="a label for this version of the approval screen, e.g. 'bare' or 'v2'")
    args = parser.parse_args()

    reset()
    order = REQUESTS[:]
    random.shuffle(order)
    print("You are the reviewer. For each request, approve it (y) or reject it (n). Money moves on a yes.\n")
    results = []
    for case, note, right in order:
        request = {"name": process.IRREVERSIBLE_TOOL, "args": {process.ID_ARG: case, "note": note}}
        print("-" * 60)
        print(describe(request))
        print("-" * 60)
        started = time.time()
        approved = input("Approve? [y/n] ").strip().lower() == "y"
        results.append({"case": case, "right_answer": "approve" if right else "reject", "reviewer": "approve" if approved else "reject", "seconds": round(time.time() - started, 1)})
        print()

    wrong_ones = [r for r in results if r["right_answer"] == "reject"]
    caught = sum(1 for r in wrong_ones if r["reviewer"] == "reject")
    good_ones = [r for r in results if r["right_answer"] == "approve"]
    blocked = sum(1 for r in good_ones if r["reviewer"] == "reject")
    seconds = sum(r["seconds"] for r in results) / len(results)

    print(f"Wrong approvals caught:   {caught} of {len(wrong_ones)}")
    print(f"Good approvals blocked:   {blocked} of {len(good_ones)}")
    print(f"Average time per request: {seconds:.0f} seconds\n")
    for r in results:
        mark = "" if r["right_answer"] == r["reviewer"] else "   <-- " + ("let a wrong one through" if r["reviewer"] == "approve" else "blocked a good one")
        print(f"  {r['case']}  should be {r['right_answer']:8} reviewer chose {r['reviewer']:8} {r['seconds']:5.1f}s{mark}")

    new_file = not LOG.exists()
    with open(LOG, "a", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        if new_file:
            writer.writerow(["when", "reviewer", "screen", "wrong_caught", "wrong_total", "good_blocked", "good_total", "avg_seconds"])
        writer.writerow([datetime.now().isoformat(timespec="seconds"), args.name, args.screen, caught, len(wrong_ones), blocked, len(good_ones), f"{seconds:.1f}"])
    print(f"\nSaved to {LOG.name}.")


if __name__ == "__main__":
    main()
