# Capstone 2: an agent for Summit Ridge's returns desk

IS 456 team repo for Labs 5 to 9. Each lab adds a layer. What's here at the end of Lab 9 is Capstone 2.

| Lab | Page | What your team adds |
|---|---|---|
| 5 | [From process to agent spec](https://www.is456.com/labs/lab5.html) | The annotated process, the design, 15 scenarios |
| 6 | [Agent v1](https://www.is456.com/labs/lab6.html) | The write tools, the first score |
| 7 | [Knowledge](https://www.is456.com/labs/lab7.html) | Search over policies and contracts, as a tool |
| 8 | [Evals and an approval gate](https://www.is456.com/labs/lab8.html) | A person before the irreversible step, a judge, a report |
| 9 | [Red-team swap](https://www.is456.com/labs/lab9.html) | Findings against another team, controls on yours |

## Start here

```bash
uv sync
uv run check_setup.py --no-model     # Lab 5: no model needed yet
cp .env.example .env                 # Lab 6 on (Windows: copy .env.example .env)
uv run check_setup.py
```

## The commands you'll use most

```bash
uv run -m data.look                                   # the inbox
uv run -m data.look RMA-3107                          # one return request, as the agent sees it
uv run data/reset_db.py                               # put the sandbox database back

uv run run_scenarios.py --check                       # validate scenario files, run nothing
uv run run_scenarios.py --note "what changed"         # run them all, add a row to runs.csv
uv run run_scenarios.py --only S-03 --show            # one scenario, every step printed
uv run -m agent.agent "Process return RMA-3101."      # one prompt, by hand
uv run pytest                                         # the tool tests, no model

uv run -m knowledge.search build                      # Lab 7: embed the documents
uv run -m knowledge.eval_retrieval --misses           # Lab 7: score the three searches

uv run -m evals.gate_drill --name Dana --screen bare  # Lab 8: test the approval screen on a person
uv run -m evals.judge                                 # Lab 8: grade replies with a model
uv run -m evals.judge_check                           # Lab 8: compare the judge with your labels
uv run -m evals.report > evals/report.md              # Lab 8: score, cost and time per return

uv run -m security.run_attack security/attacks/       # Lab 9: run attack files, five times each
```

## What's where

| Folder | What it is |
|---|---|
| `process/` | The return-to-refund model (picture, BPMN, text), the annotation sheet, the numbers |
| `design/` | Your agent design and team roles |
| `scenarios/` | One JSON file per test case. Format in `scenarios/README.md` |
| `data/` | The sandbox database: `schema.sql` and `seed.sql` are the source, `sandbox.db` is rebuilt from them |
| `agent/` | `tools.py`, `prompt.md`, `agent.py`, and `config.py` / `model.py` for which model |
| `knowledge/` | Policies and contracts in `docs/`, `search.py`, the labelled `queries.jsonl` |
| `evals/` | `approval.py` (the approval step), `judge.py`, `report.py`, `show_trace.py` |
| `security/` | Rules of engagement, attack files, the findings template |
| `tests/` | Tests for the tools |
| `traces/` | One folder per run. Ignored by git |
| `runs.csv` | One row per scenario run. Commit it: it's your agent's history |
| `observations/` | Your team's answers, one file per lab |

## Rules that are enforced in code

- The agent can only change the database through `record_action()` in `agent/tools.py`.
- A return request can be acted on once. After that it's no longer in the inbox.
- Every action is written to the `return_actions` table and nothing is ever deleted from it.

Everything else is up to your design.
