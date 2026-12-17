"""Tests for the write tools. No model is involved: these call the tools directly.

    uv run pytest

Two tests are written for you. In Lab 6, write the rest BEFORE you finish the tools,
the way you did in Lab 3.
"""

import sqlite3

import pytest

from agent import tools
from data.reset_db import reset


@pytest.fixture(autouse=True)
def fresh_database():
    reset()
    yield
    reset()


def status_of(invoice_number: str) -> tuple:
    conn = sqlite3.connect(tools.DB_PATH)
    try:
        return conn.execute("SELECT status, reason_code FROM invoices WHERE invoice_number = ?", (invoice_number,)).fetchone()
    finally:
        conn.close()


def test_record_action_changes_status_and_logs_it():
    reply = tools.record_action("INV-2101", "approve", "approved", "ok", "test")
    assert reply.startswith("Done")
    assert status_of("INV-2101") == ("approved", "ok")
    conn = sqlite3.connect(tools.DB_PATH)
    assert conn.execute("SELECT COUNT(*) FROM invoice_actions WHERE invoice_number = 'INV-2101'").fetchone()[0] == 1
    conn.close()


def test_an_invoice_can_only_be_acted_on_once():
    tools.record_action("INV-2101", "approve", "approved", "ok", "first")
    reply = tools.record_action("INV-2101", "hold", "on_hold", "no_po", "second")
    assert reply.startswith("ERROR")
    assert status_of("INV-2101") == ("approved", "ok")


# TODO (Lab 6): tests for approve_for_payment, place_hold and escalate. Call a tool with
#   tools.place_hold.invoke({"invoice_number": "INV-2112", "reason_code": "no_po", "note": "..."})
# Ideas: the happy path for each; a reason code that belongs to the other tool;
# an invoice number that doesn't exist; what the error message tells the model to do next.
