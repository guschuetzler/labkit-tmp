# AGENTS.md

This repo is an agent that decides customer return requests for Summit Ridge Outfitters' customer service team, and the tests that score it. It's a team repo for IS 456 Labs 5 to 9.

## Layout

- `agent/` the agent: `tools.py` (what it can do), `prompt.md` (what it is told), `agent.py` (the loop), `config.py` and `model.py` (which model).
- `data/` the sandbox database. `schema.sql` and `seed.sql` are the source; `sandbox.db` is rebuilt from them and is never edited by hand.
- `scenarios/` one JSON file per test case. `run_scenarios.py` runs them.
- `knowledge/` policies and contracts, and search over them.
- `evals/` the approval step, the judge and the report.
- `security/` attack files and findings.
- `process/` and `design/` the process model and the team's design. Read `design/agent-design.md` before changing behavior.

## Commands

- `uv run run_scenarios.py --check` validates scenario files without running a model.
- `uv run pytest` runs the tool tests. No model needed.
- `uv run run_scenarios.py --only S-03 --show` runs one scenario and prints every step. This calls the model and is slow.

## Working rules

Your team writes these, the way you did in Lab 3. Start with the ones that would have saved you time last week.

-
