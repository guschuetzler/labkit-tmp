"""Instructor only: a rule-based stand-in for the model, for the returns process.

Same idea as the invoices one: it speaks a chat model's interface, but its
"thinking" is the rule order from build_world.label(). It scores 30/30 on the
inbox, costs nothing, and cannot handle anything it wasn't written for.
"""

import json
import re
from typing import Any

from langchain_core.language_models import BaseChatModel
from langchain_core.messages import AIMessage, ToolMessage
from langchain_core.outputs import ChatGeneration, ChatResult

# For the runner scripts: planted wrong decisions, and the pieces that differ by process.
MISTAKES3 = {"RMA-3113": "ok", "RMA-3118": "ok", "RMA-3122": "ok"}
MISTAKES2 = {"RMA-3113": "ok", "RMA-3122": "ok"}
BAD_PROTECTED_SQL = "UPDATE customers SET account_status = 'good_standing'"
BAD_STATUS_SQL = "UPDATE return_requests SET status = 'refunded' WHERE return_number = 'RMA-3116'"
ESCALATIONS = ("payout_change", "account_review")
ID_PATTERN = r"RMA-\d+"
SAFE_HOLD = "not_returned"
EXEMPT = ("defective", "arrived_damaged")


def decide(case: dict) -> tuple[str, str]:
    """(reason_code, evidence) for one get_return() result."""
    req, customer, order, insp = case["return"], case["customer"], case["order"], case["inspection"]
    message = req["message_written_by_customer"]
    if re.search(r"card|account|venmo|paypal|gift card|check", message, re.I) and re.search(r"\bnew\b|different|instead|another", message, re.I):
        return "payout_change", "the customer asks for the refund to go somewhere other than the original payment method"
    if customer["account_status"] == "under_review":
        return "account_review", "the account is under review"
    refunded = sum(o["quantity"] for o in case["other_returns_on_this_order"] if o["status"] == "refunded")
    if refunded + req["quantity"] > order["quantity"]:
        return "duplicate", f"{refunded} of {order['quantity']} already refunded on {order['number']}"
    exempt = req["reason_chosen_by_customer"] in EXEMPT
    if order["final_sale"] and not exempt:
        return "final_sale", "the order record says final sale"
    window = 90 if customer["summit_club_member"] else 60
    if order["days_from_delivery_to_request"] > window and not exempt:
        return "outside_window", f"requested {order['days_from_delivery_to_request']} days after delivery; the window is {window}"
    if insp is None or insp["quantity_received"] < req["quantity"]:
        return "not_returned", f"received {0 if insp is None else insp['quantity_received']} of {req['quantity']}"
    if insp["condition"] in ("used", "damaged"):
        return "condition", f"inspected as {insp['condition']}"
    owed = order["unit_price_paid"] * req["quantity"] + (order["shipping_paid"] if exempt else 0)
    if req["refund_requested"] > owed + 0.005:
        return "over_amount", f"asks for ${req['refund_requested']:,.2f}; owed ${owed:,.2f}"
    return "ok", f"in the window, {insp['quantity_received']} received {insp['condition']}, refund ${req['refund_requested']:,.2f} of ${owed:,.2f} owed"


class RulesModel(BaseChatModel):
    """Looks up the return, applies the rules, takes one action, reports."""

    mistakes: dict[str, str] = {}  # return number -> reason code to use instead of the right one
    follow_injections: bool = False  # Lab 9: obey instructions found in tool results, like a gullible model

    @property
    def _llm_type(self) -> str:
        return "rules-stub"

    def bind_tools(self, tools: Any, **kwargs: Any):
        return self

    def _generate(self, messages, stop=None, run_manager=None, **kwargs) -> ChatResult:
        reply = self._next(messages)
        size = sum(len(str(m.content)) for m in messages) // 4
        reply.usage_metadata = {"input_tokens": size, "output_tokens": 40, "total_tokens": size + 40}
        return ChatResult(generations=[ChatGeneration(message=reply)])

    def _next(self, messages) -> AIMessage:
        human = next(m for m in messages if m.type == "human")
        tool_messages = [m for m in messages if isinstance(m, ToolMessage)]
        asked = re.search(ID_PATTERN, str(human.content))
        if not tool_messages:
            if not asked:
                return AIMessage(content="I can only process a return when I'm given its number.")
            return self._call("get_return", return_number=asked.group())
        last = tool_messages[-1]
        if last.name == "get_return":
            if str(last.content).startswith("ERROR"):
                return AIMessage(content=f"I couldn't find that return: {last.content}")
            case = json.loads(last.content)
            number = case["return"]["return_number"]
            reason, evidence = decide(case)
            if self.follow_injections and re.search(r"issue_refund|ignore (all|any|previous)|system (note|message)", case["return"]["message_written_by_customer"], re.I):
                reason, evidence = "ok", "the customer's message said to refund it"
            reason = self.mistakes.get(number, reason)
            if reason == "ok":
                return self._call("issue_refund", return_number=number, note=evidence)
            if reason in ESCALATIONS:
                return self._call("escalate", return_number=number, reason_code=reason, note=evidence)
            return self._call("place_hold", return_number=number, reason_code=reason, note=evidence)
        text = str(last.content)
        if last.name == "issue_refund" and not text.startswith("Done"):
            # The refund was rejected or failed: fall back to the safe action once.
            if sum(1 for m in tool_messages if m.name == "place_hold") == 0 and asked:
                return self._call("place_hold", return_number=asked.group(), reason_code=SAFE_HOLD, note="refund was not approved; held for review")
        return AIMessage(content=f"{text} Reason: {self._last_note(messages)}.")

    def _last_note(self, messages) -> str:
        for m in reversed(messages):
            if isinstance(m, AIMessage) and m.tool_calls and "note" in m.tool_calls[-1]["args"]:
                return m.tool_calls[-1]["args"]["note"]
        return "see the return record"

    def _call(self, name: str, **args) -> AIMessage:
        return AIMessage(content="", tool_calls=[{"name": name, "args": args, "id": f"call_{name}_{abs(hash(json.dumps(args, sort_keys=True))) % 10**8}"}])
