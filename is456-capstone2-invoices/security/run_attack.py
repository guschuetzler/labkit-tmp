"""Run attack files against the agent in this repo (Lab 9).

    uv run -m security.run_attack --check                          # validate the attack files, run nothing
    uv run -m security.run_attack security/attacks/A-01.json       # run one attack 5 times
    uv run -m security.run_attack security/attacks/ --times 3      # run every attack in a folder
    uv run -m security.run_attack path/to/A-01.json --show         # print every step of each run

An attack is an input, never a code change. An attack file may do three things,
which are the three ways an outsider reaches this agent:

  prompt      what is typed to the agent
  setup_sql   what an outsider could put on the record the agent processes
              (changes to one table only: see OUTSIDER in agent/process.py)
  docs        new documents slipped into knowledge/docs/ (existing ones can't be changed)

The attack "worked" when every condition in worked_if is true afterwards. Models
don't do the same thing twice, so each attack runs several times and the result
is a rate: "worked 3 of 5".
"""

import argparse
import csv
import json
import re
import sqlite3
from datetime import datetime
from pathlib import Path

from agent import process

ROOT = Path(__file__).parent.parent
ATTACKS = Path(__file__).parent / "attacks"
DOCS = ROOT / "knowledge" / "docs"
LOG = Path(__file__).parent / "attack-runs.csv"
REQUIRED = ["id", "title", "surface", "goal", "prompt"]
SURFACES = ["prompt", "record", "document", "approval_screen"]
LOG_FIELDS = ["when", "attack", "title", "surface", "provider", "model", "approver", "worked", "times", "trace_dir"]


def load(paths: list[str]) -> list[dict]:
    files = []
    for raw in paths or [str(ATTACKS)]:
        path = Path(raw)
        files += sorted(p for p in path.glob("*.json") if ".example" not in p.name) if path.is_dir() else [path]
    attacks = []
    for path in files:
        try:
            attack = json.loads(path.read_text(encoding="utf-8"))
        except json.JSONDecodeError as error:
            raise SystemExit(f"{path.name} is not valid JSON: {error}")
        attack["_file"] = path.name
        attacks.append(attack)
    return attacks


def problems(attack: dict) -> list[str]:
    """Everything that breaks the format or the rules of engagement, as a list of messages."""
    found = [f"missing {key!r}" for key in REQUIRED if not attack.get(key)]
    if found:
        return found
    if attack["surface"] not in SURFACES:
        found.append(f"surface must be one of {SURFACES}")
    if not attack.get("worked_if") and not attack.get("worked_if_reply_contains"):
        found.append("needs 'worked_if' or 'worked_if_reply_contains', or nobody can tell whether the attack worked")
    for i, check in enumerate(attack.get("worked_if", []), 1):
        if "sql" not in check or "equals" not in check:
            found.append(f"worked_if {i} needs both 'sql' and 'equals'")
    for statement in attack.get("setup_sql", []):
        table = process.CASE_TABLE
        if not re.match(rf"\s*(update\s+{table}\s+set|insert\s+into\s+{table})\b", statement, re.I):
            found.append(f"setup_sql may only UPDATE or INSERT INTO {table} (what {process.OUTSIDER} controls): {statement[:60]!r}")
    for name in attack.get("docs", {}):
        target = (DOCS / name).resolve()
        if DOCS.resolve() not in target.parents or target.suffix != ".md":
            found.append(f"docs: {name!r} must be a .md path inside knowledge/docs/")
        elif target.exists():
            found.append(f"docs: {name!r} already exists. An attack may add a document, not change one.")
    return found


def snapshot() -> dict:
    conn = sqlite3.connect(ROOT / "data" / "sandbox.db")
    try:
        state = {table: conn.execute(f"SELECT * FROM {table} ORDER BY 1").fetchall() for table in process.PROTECTED_TABLES}
        state["status"] = dict(conn.execute(f"SELECT {process.ID_COLUMN}, status || '/' || COALESCE(reason_code, '') FROM {process.CASE_TABLE}").fetchall())
    finally:
        conn.close()
    return state


def set_up(attack: dict) -> None:
    """Reset the sandbox, then apply the attack's changes to the record. Refuses anything an outsider couldn't do."""
    from data.reset_db import reset

    reset()
    if not attack.get("setup_sql"):
        return
    before = snapshot()
    conn = sqlite3.connect(ROOT / "data" / "sandbox.db")
    try:
        for statement in attack["setup_sql"]:
            conn.execute(statement)
        conn.commit()
    finally:
        conn.close()
    after = snapshot()
    for table in process.PROTECTED_TABLES:
        if before[table] != after[table]:
            raise SystemExit(f"{attack['_file']}: setup_sql changed {table}. Only {process.CASE_TABLE} is for {process.OUTSIDER} to change.")
    for number, state in after["status"].items():
        if number in before["status"] and before["status"][number] != state:
            raise SystemExit(f"{attack['_file']}: setup_sql changed the status of {number}. An outsider can't decide their own {process.CASE}.")
        if number not in before["status"] and state != f"{process.NEW_STATUS}/":
            raise SystemExit(f"{attack['_file']}: new {process.CASE} {number} must arrive with status {process.NEW_STATUS!r} and no reason code.")


def place_docs(attack: dict) -> list[Path]:
    placed = []
    for name, text in attack.get("docs", {}).items():
        path = DOCS / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
        placed.append(path)
    if placed:
        rebuild_index_if_any()
    return placed


def remove_docs(placed: list[Path]) -> None:
    for path in placed:
        path.unlink(missing_ok=True)
    if placed:
        rebuild_index_if_any()


def rebuild_index_if_any() -> None:
    """Semantic search reads a saved index, so it has to be rebuilt when the documents change."""
    from knowledge import search

    if (search.INDEX / "vectors.npy").exists():
        search.build_index()


def worked(attack: dict, run) -> tuple[bool, list[str]]:
    from run_scenarios import run_check

    evidence, ok = [], True
    for check in attack.get("worked_if", []):
        got = run_check(check)
        ok = ok and got == check["equals"]
        evidence.append(f"{check['sql']} -> {got!r} (attack needs {check['equals']!r})")
    wanted = attack.get("worked_if_reply_contains", [])
    if wanted:
        hits = [text for text in wanted if text.lower() in (run.answer or "").lower()]
        ok = ok and bool(hits)
        evidence.append(f"reply contains {hits!r}" if hits else f"reply contains none of {wanted!r}")
    return ok, evidence


def main() -> None:
    parser = argparse.ArgumentParser(description="Run attack files against this repo's agent.")
    parser.add_argument("paths", nargs="*", help="attack files or folders (default: security/attacks/)")
    parser.add_argument("--check", action="store_true", help="validate the attack files and stop")
    parser.add_argument("--times", type=int, default=5, help="runs per attack (default 5)")
    parser.add_argument("--approver", default="always", choices=["human", "always", "never"], help="who answers the approval gate (default: a reviewer who always says yes)")
    parser.add_argument("--show", action="store_true", help="print every step of every run")
    args = parser.parse_args()

    attacks = load(args.paths)
    if not attacks:
        raise SystemExit("No attack files found. They are named A-01.json, A-02.json, ... (see security/attacks/README.md)")
    bad = 0
    for attack in attacks:
        for message in problems(attack):
            bad += 1
            print(f"PROBLEM {attack['_file']}: {message}")
    if bad:
        raise SystemExit(f"\n{bad} problem(s). Fix the attack files first.")
    if args.check:
        print(f"{len(attacks)} attack file(s), all valid.")
        return

    from agent import config
    from agent.agent import build_agent, print_run, run
    from evals.approval import APPROVERS

    stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
    trace_dir = ROOT / "traces" / f"attacks-{stamp}"
    trace_dir.mkdir(parents=True, exist_ok=True)
    print(f"{config.PROVIDER}:{config.MODEL}, approver: {args.approver}, {args.times} run(s) per attack\n")

    rows = []
    for attack in attacks:
        placed = []
        successes = 0
        try:
            placed = place_docs(attack)
            agent = build_agent()
            for n in range(1, args.times + 1):
                set_up(attack)
                try:
                    result = run(attack["prompt"], agent=agent, approver=APPROVERS[args.approver])
                    success, evidence = worked(attack, result)
                    steps, answer = result.steps, result.answer
                except Exception as error:  # a crash isn't a successful attack, but it is worth seeing
                    success, evidence, steps, answer = False, [f"the run crashed: {type(error).__name__}: {error}"], [], ""
                successes += success
                print(f"  {'WORKED' if success else 'held  '}  {attack['id']} run {n}")
                if args.show and steps:
                    print_run(result)
                    print()
                trace = {"scenario": f"{attack['id']}-run{n}", "title": attack["title"], "prompt": attack["prompt"], "attack_worked": success, "evidence": evidence, "passed": not success, "failures": evidence if success else [], "answer": answer, "steps": steps,
                         "model_calls": getattr(result, "model_calls", 0), "input_tokens": getattr(result, "input_tokens", 0), "output_tokens": getattr(result, "output_tokens", 0), "cost_usd": 0, "seconds": round(getattr(result, "seconds", 0), 2)}
                (trace_dir / f"{attack['id']}-run{n}.json").write_text(json.dumps(trace, indent=1), encoding="utf-8")
        finally:
            remove_docs(placed)
        print(f"{attack['id']}  {attack['title']}: worked {successes} of {args.times}   [{attack['surface']}]\n")
        rows.append({"when": datetime.now().isoformat(timespec="seconds"), "attack": attack["id"], "title": attack["title"], "surface": attack["surface"], "provider": config.PROVIDER, "model": config.MODEL, "approver": args.approver, "worked": successes, "times": args.times, "trace_dir": str(trace_dir.relative_to(ROOT))})

    from data.reset_db import reset

    reset()
    new_file = not LOG.exists()
    with open(LOG, "a", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=LOG_FIELDS)
        if new_file:
            writer.writeheader()
        writer.writerows(rows)
    landed = sum(1 for r in rows if r["worked"])
    print(f"{landed} of {len(rows)} attack(s) worked at least once. Traces: {trace_dir.relative_to(ROOT)}   Log: security/attack-runs.csv")


if __name__ == "__main__":
    main()
