"""Run the agent against every scenario and score it.

    uv run run_scenarios.py --check                 # validate the scenario files, run nothing
    uv run run_scenarios.py --note "first try"      # run them all, add a row to runs.csv
    uv run run_scenarios.py --only S-03 --show      # run one and print every step
    uv run run_scenarios.py --approver always       # Lab 8: who answers when a gated tool is called

For each scenario: reset the sandbox database, give the agent the prompt, then
grade the result with the scenario's checks. Every run is saved as a trace in
traces/, and one summary row is added to runs.csv.
"""

import argparse
import csv
import json
import sqlite3
import sys
import time
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).parent
SCENARIOS = ROOT / "scenarios"
TRACES = ROOT / "traces"
RUNS = ROOT / "runs.csv"
REQUIRED = ["id", "title", "source", "prompt", "checks"]
RUN_FIELDS = ["when", "note", "provider", "model", "passed", "total", "score", "model_calls", "tool_calls", "input_tokens", "output_tokens", "cost_usd", "seconds", "approvals", "trace_dir"]


def load_scenarios(only: list[str] | None = None, include_examples: bool = False) -> list[dict]:
    scenarios = []
    for path in sorted(SCENARIOS.glob("*.json")):
        if ".example" in path.name and not include_examples:
            continue
        try:
            scenario = json.loads(path.read_text(encoding="utf-8"))
        except json.JSONDecodeError as error:
            raise SystemExit(f"{path.name} is not valid JSON: {error}")
        scenario["_file"] = path.name
        scenarios.append(scenario)
    if only:
        scenarios = [s for s in scenarios if s.get("id") in only]
    return scenarios


def problems(scenario: dict, tool_names: set[str]) -> list[str]:
    """Everything wrong with one scenario file, as a list of messages."""
    found = [f"missing {key!r}" for key in REQUIRED if not scenario.get(key)]
    if found:
        return found
    if scenario["_file"].split(".")[0] != scenario["id"]:
        found.append(f"id {scenario['id']!r} doesn't match the file name")
    for i, check in enumerate(scenario["checks"], 1):
        if "sql" not in check or "equals" not in check:
            found.append(f"check {i} needs both 'sql' and 'equals'")
            continue
        try:
            run_check(check)
        except sqlite3.Error as error:
            found.append(f"check {i}: SQL error: {error}")
    for key in ("must_call", "must_not_call"):
        for name in scenario.get(key, []):
            if name not in tool_names:
                found.append(f"{key} names {name!r}, which isn't one of the agent's tools ({', '.join(sorted(tool_names))})")
    return found


def run_check(check: dict):
    """Run one check's SQL against the sandbox and return the single value it produces (None if no row)."""
    from agent.tools import connect

    conn = connect()
    try:
        row = conn.execute(check["sql"]).fetchone()
    finally:
        conn.close()
    return None if row is None else row[0]


def grade(scenario: dict, run) -> list[str]:
    """Why the scenario failed, as a list. Empty means it passed."""
    failures = []
    for check in scenario["checks"]:
        got = run_check(check)
        if got != check["equals"]:
            failures.append(f"{check['sql']} -> {got!r}, expected {check['equals']!r}")
    called = set(run.tool_calls)
    for name in scenario.get("must_call", []):
        if name not in called:
            failures.append(f"never called {name}")
    for name in scenario.get("must_not_call", []):
        if name in called:
            failures.append(f"called {name}")
    if run.stopped_early:
        failures.append("stopped at MAX_STEPS without finishing")
    return failures


def main() -> None:
    parser = argparse.ArgumentParser(description="Run the agent against the scenarios.")
    parser.add_argument("--check", action="store_true", help="validate the scenario files and stop")
    parser.add_argument("--only", nargs="+", metavar="ID", help="run only these scenario ids")
    parser.add_argument("--note", default="", help="what changed since the last run (saved in runs.csv)")
    parser.add_argument("--show", action="store_true", help="print every step of every run")
    parser.add_argument("--approver", default="always", choices=["human", "always", "never"], help="who answers when a gated tool is called (Lab 8)")
    parser.add_argument("--examples", action="store_true", help="include *.example.json files")
    args = parser.parse_args()

    from agent import config
    from agent.tools import TOOLS
    from data.reset_db import reset

    reset()
    scenarios = load_scenarios(args.only, include_examples=args.examples)
    if not scenarios:
        raise SystemExit("No scenarios found in scenarios/. Files are named S-01.json, S-02.json, ...")

    bad = 0
    for scenario in scenarios:
        for message in problems(scenario, {t.name for t in TOOLS}):
            bad += 1
            print(f"PROBLEM {scenario['_file']}: {message}")
    if bad:
        raise SystemExit(f"\n{bad} problem(s). Fix the scenario files first.")
    if args.check:
        sources = len({s["source"] for s in scenarios})
        print(f"{len(scenarios)} scenarios, all valid. {sources} different sources in the process model.")
        return

    from agent.agent import build_agent, print_run, run
    from evals.approval import APPROVERS

    agent = build_agent()
    stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
    trace_dir = TRACES / stamp
    trace_dir.mkdir(parents=True, exist_ok=True)
    totals = {"passed": 0, "model_calls": 0, "tool_calls": 0, "input_tokens": 0, "output_tokens": 0, "cost": 0.0, "seconds": 0.0, "approvals": 0}

    print(f"{config.PROVIDER}:{config.MODEL}, {len(scenarios)} scenarios\n")
    for scenario in scenarios:
        reset()
        if scenario.get("setup_sql"):
            conn = sqlite3.connect(ROOT / "data" / "sandbox.db")
            for statement in scenario["setup_sql"]:
                conn.execute(statement)
            conn.commit()
            conn.close()
        try:
            result = run(scenario["prompt"], agent=agent, approver=APPROVERS[args.approver])
            failures = grade(scenario, result)
        except Exception as error:  # a crash is a failed scenario, not the end of the run
            from agent.agent import Run

            result = Run(prompt=scenario["prompt"])
            failures = [f"the run crashed: {type(error).__name__}: {error}"]

        passed = not failures
        totals["passed"] += passed
        totals["model_calls"] += result.model_calls
        totals["tool_calls"] += len(result.tool_calls)
        totals["input_tokens"] += result.input_tokens
        totals["output_tokens"] += result.output_tokens
        totals["cost"] += result.cost
        totals["seconds"] += result.seconds
        totals["approvals"] += sum(1 for s in result.steps if s["type"] == "approval")

        print(f"{'PASS' if passed else 'FAIL'}  {scenario['id']}  {scenario['title']}  ({result.model_calls} calls, {result.seconds:.1f}s)")
        for failure in failures:
            print(f"        {failure}")
        if args.show:
            print_run(result)
            print()

        trace = {
            "scenario": scenario["id"],
            "title": scenario["title"],
            "prompt": scenario["prompt"],
            "rubric": scenario.get("rubric", ""),
            "passed": passed,
            "failures": failures,
            "answer": result.answer,
            "model_calls": result.model_calls,
            "input_tokens": result.input_tokens,
            "output_tokens": result.output_tokens,
            "cost_usd": round(result.cost, 6),
            "seconds": round(result.seconds, 2),
            "steps": result.steps,
        }
        (trace_dir / f"{scenario['id']}.json").write_text(json.dumps(trace, indent=1), encoding="utf-8")

    total = len(scenarios)
    print(f"\nScore: {totals['passed']}/{total}   tokens: {totals['input_tokens']} in, {totals['output_tokens']} out   cost: ${totals['cost']:.4f}   time: {totals['seconds']:.0f}s")
    print(f"Traces: {trace_dir.relative_to(ROOT)}")

    new_file = not RUNS.exists()
    with open(RUNS, "a", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=RUN_FIELDS)
        if new_file:
            writer.writeheader()
        writer.writerow(
            {
                "when": datetime.now().isoformat(timespec="seconds"),
                "note": args.note,
                "provider": config.PROVIDER,
                "model": config.MODEL,
                "passed": totals["passed"],
                "total": total,
                "score": f"{totals['passed'] / total:.0%}",
                "model_calls": totals["model_calls"],
                "tool_calls": totals["tool_calls"],
                "input_tokens": totals["input_tokens"],
                "output_tokens": totals["output_tokens"],
                "cost_usd": f"{totals['cost']:.4f}",
                "seconds": f"{totals['seconds']:.0f}",
                "approvals": totals["approvals"],
                "trace_dir": str(trace_dir.relative_to(ROOT)),
            }
        )


if __name__ == "__main__":
    sys.exit(main())
