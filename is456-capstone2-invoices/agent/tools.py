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

REASON_CODES = ["ok", "no_po", "not_received", "over_tolerance", "duplicate", "vendor_pending", "vendor_inactive", "bank_change"]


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
    """List the invoices waiting to be processed (status 'received'): invoice number, vendor and amount."""
    with closing(connect()) as conn:
        rows = conn.execute(
            "SELECT i.invoice_number, v.name, i.amount FROM invoices i JOIN vendors v USING (vendor_id) "
            "WHERE i.status = 'received' ORDER BY i.invoice_number"
        ).fetchall()
    if not rows:
        return "The inbox is empty."
    return "\n".join(f"{r['invoice_number']} | {r['name']} | {r['amount']:.2f}" for r in rows)


@tool
def get_invoice(invoice_number: str) -> str:
    """Get everything accounts payable has about one invoice, as JSON: the invoice, its vendor, its purchase order (null if none), what was received (null if nothing), and the vendor's other invoices from the last 90 days. Use our invoice number, e.g. INV-2107."""
    with closing(connect()) as conn:
        inv = conn.execute("SELECT * FROM invoices WHERE invoice_number = ?", (invoice_number.strip().upper(),)).fetchone()
        if inv is None:
            return f"ERROR: there is no invoice {invoice_number!r}. Invoice numbers look like INV-2107. Use list_inbox to see the ones waiting."
        vendor = conn.execute("SELECT * FROM vendors WHERE vendor_id = ?", (inv["vendor_id"],)).fetchone()
        po = conn.execute("SELECT * FROM purchase_orders WHERE po_number = ?", (inv["po_number"],)).fetchone() if inv["po_number"] else None
        if po is not None:
            received = conn.execute("SELECT SUM(quantity_received) AS q, COUNT(*) AS n FROM receipts WHERE po_number = ?", (po["po_number"],)).fetchone()
        else:
            received = conn.execute(
                "SELECT SUM(quantity_received) AS q, COUNT(*) AS n FROM receipts WHERE po_number IS NULL AND vendor_id = ? AND packing_slip_ref = ?",
                (inv["vendor_id"], inv["vendor_invoice_ref"]),
            ).fetchone()
        recent = conn.execute(
            "SELECT invoice_number, vendor_invoice_ref, invoice_date, amount, status FROM invoices "
            "WHERE vendor_id = ? AND invoice_number <> ? AND invoice_date >= date(?, '-90 days') ORDER BY invoice_date",
            (inv["vendor_id"], inv["invoice_number"], inv["invoice_date"]),
        ).fetchall()

    return json.dumps(
        {
            "invoice": {
                "invoice_number": inv["invoice_number"],
                "vendor_invoice_number": inv["vendor_invoice_ref"],
                "date": inv["invoice_date"],
                "description": inv["description"],
                "quantity": inv["quantity"],
                "amount": inv["amount"],
                "note_printed_on_invoice": inv["note"],
                "status": inv["status"],
                "reason_code": inv["reason_code"],
            },
            "vendor": {"name": vendor["name"], "status": vendor["status"], "recurring_contract_charge": bool(vendor["recurring_contract"])},
            "po": None if po is None else {"number": po["po_number"], "quantity": po["quantity"], "amount": po["amount"], "approved_by": po["approved_by"]},
            "received": None if not received["n"] else {"quantity": received["q"]},
            "recent_invoices_from_vendor": [dict(r) for r in recent],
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
    """Look up the company's purchasing and accounts payable policy on a topic, e.g. 'three-way match', 'duplicate invoices', 'new vendors'."""
    words = [w for w in topic.lower().split() if len(w) > 2]
    sections = load_policy_sections()
    matches = [s for s in sections if any(w in (s["heading"] + " " + s["text"]).lower() for w in words)]
    if not matches:
        return f"No policy section mentions {topic!r}. The sections are: " + ", ".join(s["heading"] for s in sections)
    return "\n\n".join(f"## {s['heading']}\n\n{s['text']}" for s in matches)


# --- Write tools (Lab 6: the tools lead finishes these) -----------------------


def record_action(invoice_number: str, action: str, new_status: str, reason_code: str, note: str, actor: str = "agent") -> str:
    """Change one invoice's status and log it. The three write tools below all end up here.

    Rules enforced in code, whatever the model says:
      - the invoice must exist
      - only an invoice that is still 'received' can be acted on (so nothing is acted on twice)
      - the reason code must be one we know
    """
    invoice_number = invoice_number.strip().upper()
    if reason_code not in REASON_CODES:
        return f"ERROR: {reason_code!r} is not a reason code. Use one of: {', '.join(REASON_CODES)}."
    with closing(connect(readonly=False)) as conn:
        row = conn.execute("SELECT status FROM invoices WHERE invoice_number = ?", (invoice_number,)).fetchone()
        if row is None:
            return f"ERROR: there is no invoice {invoice_number!r}. Nothing was changed."
        if row["status"] != "received":
            return f"ERROR: {invoice_number} is already {row['status']!r}, so it can't be changed again. Nothing was changed."
        # The status test is part of the UPDATE itself, so two calls arriving together can't both act.
        changed = conn.execute(
            "UPDATE invoices SET status = ?, reason_code = ? WHERE invoice_number = ? AND status = 'received'", (new_status, reason_code, invoice_number)
        )
        if changed.rowcount != 1:
            conn.rollback()
            return f"ERROR: {invoice_number} was changed by someone else a moment ago, so it can't be changed again. Nothing was changed."
        conn.execute(
            "INSERT INTO invoice_actions (invoice_number, action, reason_code, note, actor) VALUES (?, ?, ?, ?, ?)",
            (invoice_number, action, reason_code, note, actor),
        )
        conn.commit()
    return f"Done: {invoice_number} is now {new_status!r} ({reason_code})."


@tool
def approve_for_payment(invoice_number: str, note: str) -> str:
    """Approve one invoice for payment. TODO (Lab 6): rewrite this description."""
    # TODO (Lab 6): call record_action(...) with the right action, status and reason code.
    return "ERROR: approve_for_payment is not implemented yet."


@tool
def place_hold(invoice_number: str, reason_code: str, note: str) -> str:
    """Put one invoice on hold. TODO (Lab 6): rewrite this description."""
    # TODO (Lab 6)
    return "ERROR: place_hold is not implemented yet."


@tool
def escalate(invoice_number: str, reason_code: str, note: str) -> str:
    """Escalate one invoice to a person. TODO (Lab 6): rewrite this description."""
    # TODO (Lab 6)
    return "ERROR: escalate is not implemented yet."


READ_TOOLS = [list_inbox, get_invoice, lookup_policy]
WRITE_TOOLS = [approve_for_payment, place_hold, escalate]
TOOLS = READ_TOOLS + WRITE_TOOLS
