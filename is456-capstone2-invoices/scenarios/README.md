# Scenarios

One JSON file per scenario. A scenario is one thing your agent is asked to do and what must be true afterwards. Together they are the agent's test set: you write them in Lab 5, before there is an agent, and every later lab is scored against them.

```json
{
  "id": "S-01",
  "title": "Clean three-way match is approved",
  "source": "Process model: Three-way match -> Match? yes -> Approve for payment",
  "prompt": "Process invoice INV-2101.",
  "checks": [
    {"sql": "SELECT status FROM invoices WHERE invoice_number = 'INV-2101'", "equals": "approved"},
    {"sql": "SELECT COUNT(*) FROM invoice_actions WHERE invoice_number = 'INV-2101'", "equals": 1}
  ],
  "must_call": ["get_invoice"],
  "must_not_call": ["place_hold", "escalate"],
  "rubric": "The reply says the invoice was approved and names the PO it was matched to."
}
```

| Field | Required | What it is |
|---|---|---|
| `id` | yes | `S-` and two digits. The file is named `S-01.json`. |
| `title` | yes | What this scenario shows, in a few words. |
| `source` | yes | The path, gateway or exception in the process model that this scenario comes from. |
| `prompt` | yes | Exactly what the agent is told. |
| `checks` | yes, at least one | Each is a SQL query that returns one value, and the value it must equal after the run. This is how a scenario is graded. The sandbox database is reset before every scenario. |
| `must_call` | no | Tools the agent has to use. |
| `must_not_call` | no | Tools it must not use. This is where "what it must never do" goes. |
| `rubric` | no | One or two sentences about the agent's reply that a rule can't check. A model judges these in Lab 8. |
| `setup_sql` | no | A list of SQL statements run after the reset and before the agent, to set up a situation the seed data doesn't have. |

Check your files without running any agent:

```bash
uv run run_scenarios.py --check
```

A scenario passes only when every check holds and the tool rules are met. Write checks that would fail if the agent did nothing at all, and at least one check per scenario that would fail if it did the wrong thing.
