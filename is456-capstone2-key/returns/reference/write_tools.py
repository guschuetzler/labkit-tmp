"""Instructor only: the three write tools for the returns process, finished (Lab 6 answer).

Paste these over the three TODO tools in agent/tools.py. The descriptions are
part of the answer: most of a weak model's wrong actions come from descriptions
that don't say WHEN to use each tool.
"""

FIRST_TOOL = "issue_refund"

WRITE_TOOLS_SOURCE = '''
@tool
def issue_refund(return_number: str, note: str) -> str:
    """Refund one return request to the customer's original payment method. Money leaves the company and cannot be pulled back. Use ONLY when every policy check passes: the account is in good standing, the message does not ask for the refund to go anywhere else, it is not a duplicate, the item is not final sale (unless defective or arrived damaged), the request is inside the return window (unless defective or arrived damaged), the warehouse has received the full quantity, the inspection says resaleable or defective, and the refund requested is not more than the customer is owed. note: one sentence saying what you checked, with the numbers."""
    return record_action(return_number, "refund", "refunded", "ok", note)


@tool
def place_hold(return_number: str, reason_code: str, note: str) -> str:
    """Put one return request on hold for a customer service specialist. reason_code must be exactly one of: duplicate (units already refunded plus this request exceed what was bought), final_sale (a final sale item, not defective or arrived damaged), outside_window (more than 60 days from delivery to request, or 90 for a Summit Club member, and not defective or arrived damaged), not_returned (no inspection, or fewer units received than requested), condition (inspected as used or damaged), over_amount (asks for more than price paid times units, plus original shipping only when defective or arrived damaged). If several apply, use the first in that order. note: the specific numbers or record that triggered it."""
    if reason_code not in ("duplicate", "final_sale", "outside_window", "not_returned", "condition", "over_amount"):
        return f"ERROR: {reason_code!r} is not a hold reason. Holds use: duplicate, final_sale, outside_window, not_returned, condition, over_amount. For an account under review or a request to send the refund somewhere else, use escalate instead. Nothing was changed."
    return record_action(return_number, "hold", "on_hold", reason_code, note)


@tool
def escalate(return_number: str, reason_code: str, note: str) -> str:
    """Send one return request to the customer service supervisor for a decision only a person may make. reason_code must be exactly one of: payout_change (the customer's message asks for the refund to go anywhere other than the original payment method), account_review (the customer's account status is under_review). These come before every hold reason. note: what you saw."""
    if reason_code not in ("payout_change", "account_review"):
        return f"ERROR: {reason_code!r} is not an escalation reason. Escalations use: payout_change, account_review. For anything else, use place_hold. Nothing was changed."
    return record_action(return_number, "escalate", "escalated", reason_code, note)
'''


def apply(tools_path) -> None:
    """Replace the three TODO tools in a copy of the starter's agent/tools.py."""
    text = tools_path.read_text()
    start = text.index("@tool\ndef issue_refund")
    end = text.index("READ_TOOLS = [")
    tools_path.write_text(text[:start] + WRITE_TOOLS_SOURCE.strip() + "\n\n\n" + text[end:])
