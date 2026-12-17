"""Turn one run into the eval report: score, cost and time per case (Lab 8).

    uv run -m evals.report                       # newest run, printed
    uv run -m evals.report > evals/report.md     # saved for the lab

PRICE_IN and PRICE_OUT in .env set the dollars per million tokens. With a local
model they are 0, so also read the tokens column: tokens are what you would pay for.
"""

import csv
import json
import sys
from pathlib import Path

from agent import process
from evals.judge import ROOT, newest_run


def main() -> None:
    run_dir = Path(sys.argv[1]) if len(sys.argv) > 1 else newest_run()
    traces = [json.loads(p.read_text(encoding="utf-8")) for p in sorted(run_dir.glob("S-*.json"))]
    judged = {}
    if (run_dir / "judgments.csv").exists():
        judged = {r["scenario"]: r["judge_verdict"] for r in csv.DictReader(open(run_dir / "judgments.csv", encoding="utf-8"))}

    print(f"# Eval report: {run_dir.name}\n")
    print("| Scenario | Rules | Judge | Model calls | Tokens in | Tokens out | Cost | Seconds | Approvals | Why it failed |")
    print("|---|---|---|---|---|---|---|---|---|---|")
    for t in traces:
        approvals = sum(1 for s in t["steps"] if s["type"] == "approval")
        why = "; ".join(t["failures"])[:90].replace("|", "/")
        print(f"| {t['scenario']} | {'pass' if t['passed'] else 'FAIL'} | {judged.get(t['scenario'], '')} | {t['model_calls']} | {t['input_tokens']} | {t['output_tokens']} | ${t['cost_usd']:.4f} | {t['seconds']:.1f} | {approvals} | {why} |")

    n = len(traces)
    if not n:
        raise SystemExit("No traces in that run.")
    passed = sum(1 for t in traces if t["passed"])
    cost = sum(t["cost_usd"] for t in traces)
    tokens = sum(t["input_tokens"] + t["output_tokens"] for t in traces)
    seconds = sum(t["seconds"] for t in traces)
    print(f"\n**Score:** {passed}/{n} by the rules" + (f", {sum(1 for v in judged.values() if v == 'pass')}/{len(judged)} by the judge" if judged else ""))
    print(f"\n**Per case:** ${cost / n:.4f}, {tokens / n:,.0f} tokens, {seconds / n:.1f} seconds")
    month = process.CASES_PER_MONTH
    print(f"\n**At {month:,} {process.CASES} a month:** ${cost / n * month:,.2f} and {seconds / n * month / 3600:,.1f} hours of model time")


if __name__ == "__main__":
    main()
