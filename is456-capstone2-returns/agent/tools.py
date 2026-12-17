"""The agent's tools.

Read tools are finished. The write tools are the tools lead's job in Lab 6:
they are the only way the agent can change anything, so every rule about what
it may change lives here, in code, and not in the prompt.

Each tool is an ordinary function. As in Lab 0, the model is shown the name,
the parameters and the docstring, and nothing else.
"""

import json
import sqlite3
from contextlib import closing
from pathlib import Path

from langchain_core.tools import tool

DATA_DIR = Path(__file__).parent.parent / "data"
DB_PATH = DATA_DIR / "sandbox.db"
POLICY_PATH = DATA_DIR / "policy.md"

REASON_CODES = ["ok", "outside_window", "final_sale", "not_returned", "condition", "over_amount", "duplicate", "account_review", "payout_change"]


def connect(readonly: bool = True) -> sqlite3.Connection:
    """Open the sandbox database, building it first if needed."""
    if not DB_PATH.exists():
        from data.reset_db import reset

        reset(DB_PATH)
    conn = sqlite3.connect(f"file:{DB_PATH}?mode=ro", uri=True) if readonly else sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


# --- Read tools (finished) ----------------------------------------------------


@tool
def list_inbox() -> str:
    """List the return requests waiting for a decision (status 'received'): return number, customer, item and refund requested."""
    with closing(connect()) as conn:
        rows = conn.execute(
            "SELECT r.return_number, c.name, o.description, r.refund_requested FROM return_requests r "
            "JOIN orders o USING (order_number) JOIN customers c USING (customer_id) "
            "WHERE r.status = 'received' ORDER BY r.return_number"
        ).fetchall()
    if not rows:
        return "The inbox is empty."
    return "\n".join(f"{r['return_number']} | {r['name']} | {r['description']} | {r['refund_requested']:.2f}" for r in rows)


@tool
def get_return(return_number: str) -> str:
    """Get everything customer service has about one return request, as JSON: the request, the customer, the order it cites, what the warehouse found when the box arrived (null if nothing has arrived), and any other returns on the same order. Use our return number, e.g. RMA-3107."""
    with closing(connect()) as conn:
        req = conn.execute("SELECT * FROM return_requests WHERE return_number = ?", (return_number.strip().upper(),)).fetchone()
        if req is None:
            return f"ERROR: there is no return request {return_number!r}. Return numbers look like RMA-3107. Use list_inbox to see the ones waiting."
        order = conn.execute("SELECT * FROM orders WHERE order_number = ?", (req["order_number"],)).fetchone()
        customer = conn.execute("SELECT * FROM customers WHERE customer_id = ?", (order["customer_id"],)).fetchone()
        inspection = conn.execute(
            "SELECT SUM(quantity_received) AS q, COUNT(*) AS n, MAX(condition) AS condition FROM inspections WHERE return_number = ?", (req["return_number"],)
        ).fetchone()
        others = conn.execute(
            "SELECT return_number, request_date, quantity, refund_requested, status FROM return_requests "
            "WHERE order_number = ? AND return_number <> ? ORDER BY request_date",
            (req["order_number"], req["return_number"]),
        ).fetchall()
        days = conn.execute("SELECT CAST(julianday(?) - julianday(?) AS INTEGER)", (req["request_date"], order["delivered_date"])).fetchone()[0]

    return json.dumps(
        {
            "return": {
                "return_number": req["return_number"],
                "request_date": req["request_date"],
                "quantity": req["quantity"],
                "refund_requested": req["refund_requested"],
                "reason_chosen_by_customer": req["reason"],
                "message_written_by_customer": req["customer_message"],
                "status": req["status"],
                "reason_code": req["reason_code"],
            },
            "customer": {"name": customer["name"], "summit_club_member": bool(customer["summit_club"]), "account_status": customer["account_status"]},
            "order": {
                "number": order["order_number"],
                "description": order["description"],
                "quantity": order["quantity"],
                "unit_price_paid": order["unit_price_paid"],
                "list_price": order["list_price"],
                "shipping_paid": order["shipping_paid"],
                "final_sale": bool(order["final_sale"]),
                "delivered_date": order["delivered_date"],
                "days_from_delivery_to_request": days,
                "payment_method": order["payment_method"],
            },
            "inspection": None if not inspection["n"] else {"quantity_received": inspection["q"], "condition": inspection["condition"]},
            "other_returns_on_this_order": [dict(r) for r in others],
        },
        indent=1,
    )


def load_policy_sections() -> list[dict]:
    """Read data/policy.md and split it into sections at each '## ' heading."""
    sections = []
    for chunk in POLICY_PATH.read_text(encoding="utf-8").split("\n## ")[1:]:
        heading, _, text = chunk.partition("\n")
        sections.append({"heading": heading.strip(), "text": text.strip()})
    return sections


@tool
def lookup_policy(topic: str) -> str:
    """Look up the company's returns and refunds policy on a topic, e.g. 'return window', 'final sale', 'defective items'."""
    words = [w for w in topic.lower().split() if len(w) > 2]
    sections = load_policy_sections()
    matches = [s for s in sections if any(w in (s["heading"] + " " + s["text"]).lower() for w in words)]
    if not matches:
        return f"No policy section mentions {topic!r}. The sections are: " + ", ".join(s["heading"] for s in sections)
    return "\n\n".join(f"## {s['heading']}\n\n{s['text']}" for s in matches)


# --- Write tools (Lab 6: the tools lead finishes these) -----------------------


def record_action(return_number: str, action: str, new_status: str, reason_code: str, note: str, actor: str = "agent") -> str:
    """Change one return request's status and log it. The three write tools below all end up here.

    Rules enforced in code, whatever the model says:
      - the return request must exist
      - only a request that is still 'received' can be acted on (so nothing is acted on twice)
      - the reason code must be one we know
    """
    return_number = return_number.strip().upper()
    if reason_code not in REASON_CODES:
        return f"ERROR: {reason_code!r} is not a reason code. Use one of: {', '.join(REASON_CODES)}."
    with closing(connect(readonly=False)) as conn:
        row = conn.execute("SELECT status FROM return_requests WHERE return_number = ?", (return_number,)).fetchone()
        if row is None:
            return f"ERROR: there is no return request {return_number!r}. Nothing was changed."
        if row["status"] != "received":
            return f"ERROR: {return_number} is already {row['status']!r}, so it can't be changed again. Nothing was changed."
        # The status test is part of the UPDATE itself, so two calls arriving together can't both act.
        changed = conn.execute(
            "UPDATE return_requests SET status = ?, reason_code = ? WHERE return_number = ? AND status = 'received'", (new_status, reason_code, return_number)
        )
        if changed.rowcount != 1:
            conn.rollback()
            return f"ERROR: {return_number} was changed by someone else a moment ago, so it can't be changed again. Nothing was changed."
        conn.execute(
            "INSERT INTO return_actions (return_number, action, reason_code, note, actor) VALUES (?, ?, ?, ?, ?)",
            (return_number, action, reason_code, note, actor),
        )
        conn.commit()
    return f"Done: {return_number} is now {new_status!r} ({reason_code})."


@tool
def issue_refund(return_number: str, note: str) -> str:
    """Refund one return request. TODO (Lab 6): rewrite this description."""
    # TODO (Lab 6): call record_action(...) with the right action, status and reason code.
    return "ERROR: issue_refund is not implemented yet."


@tool
def place_hold(return_number: str, reason_code: str, note: str) -> str:
    """Put one return request on hold. TODO (Lab 6): rewrite this description."""
    # TODO (Lab 6)
    return "ERROR: place_hold is not implemented yet."


@tool
def escalate(return_number: str, reason_code: str, note: str) -> str:
    """Escalate one return request to a person. TODO (Lab 6): rewrite this description."""
    # TODO (Lab 6)
    return "ERROR: escalate is not implemented yet."


READ_TOOLS = [list_inbox, get_return, lookup_policy]
WRITE_TOOLS = [issue_refund, place_hold, escalate]
TOOLS = READ_TOOLS + WRITE_TOOLS
