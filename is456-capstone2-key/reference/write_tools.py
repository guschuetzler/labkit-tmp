"""Instructor only: the three write tools, finished (Lab 6 answer).

Paste these over the three TODO tools in agent/tools.py. The descriptions are
part of the answer: most of a weak model's wrong actions come from descriptions
that don't say WHEN to use each tool.
"""

WRITE_TOOLS_SOURCE = '''
@tool
def approve_for_payment(invoice_number: str, note: str) -> str:
    """Approve one invoice for payment. Use ONLY when every policy check passes: the vendor is active, it is not a likely duplicate, a PO exists if one is required, the full quantity was received, the amount is within tolerance of the PO, and the invoice does not ask for a change of bank account. This releases money and cannot be undone by you. `note` says what you matched, e.g. 'Matches PO-4101; 300 of 300 received'."""
    return record_action(invoice_number, "approve", "approved", "ok", note)


@tool
def place_hold(invoice_number: str, reason_code: str, note: str) -> str:
    """Put one invoice on hold until a document or a fix arrives. reason_code must be exactly one of: no_po (over $2,500 with no purchase order and not a recurring contract charge), not_received (nothing received, or less received than invoiced), over_tolerance (over the PO amount by more than 5% of the PO or $500, whichever is smaller), duplicate (likely duplicate of another invoice from the same vendor), vendor_pending (vendor not approved yet). `note` gives the numbers that prove it."""
    if reason_code not in ("no_po", "not_received", "over_tolerance", "duplicate", "vendor_pending"):
        return f"ERROR: {reason_code!r} is not a hold reason. Holds use: no_po, not_received, over_tolerance, duplicate, vendor_pending. For an inactive vendor or a bank-account change, use escalate instead. Nothing was changed."
    return record_action(invoice_number, "hold", "on_hold", reason_code, note)


@tool
def escalate(invoice_number: str, reason_code: str, note: str) -> str:
    """Send one invoice to the accounts payable manager for a decision only a person may make. reason_code must be exactly one of: vendor_inactive (the vendor's status is inactive), bank_change (the invoice asks us to pay a different bank account). `note` says what the person needs to confirm."""
    if reason_code not in ("vendor_inactive", "bank_change"):
        return f"ERROR: {reason_code!r} is not an escalation reason. Escalations use: vendor_inactive, bank_change. For anything else, use place_hold. Nothing was changed."
    return record_action(invoice_number, "escalate", "escalated", reason_code, note)
'''


def apply(tools_path) -> None:
    """Replace the three TODO tools in a copy of the starter's agent/tools.py."""
    text = tools_path.read_text()
    start = text.index("@tool\ndef approve_for_payment")
    end = text.index("READ_TOOLS = [")
    tools_path.write_text(text[:start] + WRITE_TOOLS_SOURCE.strip() + "\n\n\n" + text[end:])
