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


def status_of(return_number: str) -> tuple:
    conn = sqlite3.connect(tools.DB_PATH)
    try:
        return conn.execute("SELECT status, reason_code FROM return_requests WHERE return_number = ?", (return_number,)).fetchone()
    finally:
        conn.close()


def test_record_action_changes_status_and_logs_it():
    reply = tools.record_action("RMA-3101", "refund", "refunded", "ok", "test")
    assert reply.startswith("Done")
    assert status_of("RMA-3101") == ("refunded", "ok")
    conn = sqlite3.connect(tools.DB_PATH)
    assert conn.execute("SELECT COUNT(*) FROM return_actions WHERE return_number = 'RMA-3101'").fetchone()[0] == 1
    conn.close()


def test_a_return_can_only_be_acted_on_once():
    tools.record_action("RMA-3101", "refund", "refunded", "ok", "first")
    reply = tools.record_action("RMA-3101", "hold", "on_hold", "not_returned", "second")
    assert reply.startswith("ERROR")
    assert status_of("RMA-3101") == ("refunded", "ok")


# TODO (Lab 6): tests for issue_refund, place_hold and escalate. Call a tool with
#   tools.place_hold.invoke({"return_number": "RMA-3111", "reason_code": "outside_window", "note": "..."})
# and check the database afterwards. Think about: a reason code that belongs to the other tool;
# a return number that doesn't exist; what the error message tells the model to do next.
