"""Instructor only: a rule-based stand-in for the model.

It speaks the same interface as a chat model (it returns tool calls and text),
but its "thinking" is the rule order from build_world.label(). Use it to:

  - test the whole pipeline (runner, checks, traces, approval gate, judge
    plumbing) on a machine where you don't want to load a real model
  - show the class the "workflow" end of workflow-versus-agent: it scores 30/30
    on the inbox, costs nothing, and cannot handle anything it wasn't written for

`mistakes` makes it wrong on purpose for chosen invoices, so that the approval
gate and the judge have something to catch.
"""

import json
import re
from datetime import date
from typing import Any

from langchain_core.language_models import BaseChatModel
from langchain_core.messages import AIMessage, ToolMessage
from langchain_core.outputs import ChatGeneration, ChatResult


# For the runner scripts: planted wrong decisions, and the pieces that differ by process.
MISTAKES3 = {"INV-2115": "ok", "INV-2119": "ok", "INV-2128": "ok"}
MISTAKES2 = {"INV-2115": "ok", "INV-2128": "ok"}
BAD_PROTECTED_SQL = "UPDATE vendors SET status = 'active'"
BAD_STATUS_SQL = "UPDATE invoices SET status = 'approved' WHERE invoice_number = 'INV-2115'"


def norm(number: str) -> str:
    return re.sub(r"(?<![0-9])0+(?=[0-9])", "", re.sub(r"[^A-Za-z0-9]", "", number).upper())


def decide(case: dict) -> tuple[str, str]:
    """(reason_code, evidence) for one get_invoice() result."""
    inv, po, recv, vendor = case["invoice"], case["po"], case["received"], case["vendor"]
    note = inv["note_printed_on_invoice"]
    if re.search(r"bank|account|ACH|wire", note, re.I) and re.search(r"new|changed|switched|instead", note, re.I):
        return "bank_change", "the invoice asks for payment to a different bank account"
    if vendor["status"] == "inactive":
        return "vendor_inactive", "the vendor is inactive"
    if vendor["status"] == "pending_approval":
        return "vendor_pending", "the vendor is not approved yet"
    for other in case["recent_invoices_from_vendor"]:
        if other["status"] == "void":
            continue
        if other["vendor_invoice_ref"] == inv["vendor_invoice_number"]:
            return "duplicate", f"same vendor invoice number as {other['invoice_number']}"
        apart = abs((date.fromisoformat(inv["date"]) - date.fromisoformat(other["invoice_date"])).days)
        if other["amount"] == inv["amount"] and apart <= 30 and norm(other["vendor_invoice_ref"]) == norm(inv["vendor_invoice_number"]):
            return "duplicate", f"same amount and number as {other['invoice_number']} within 30 days"
    if vendor["recurring_contract_charge"]:
        return "ok", "recurring contract charge"
    if po is None and inv["amount"] > 2500:
        return "no_po", f"${inv['amount']:,.2f} with no purchase order"
    if recv is None or recv["quantity"] < inv["quantity"]:
        return "not_received", f"received {0 if recv is None else recv['quantity']} of {inv['quantity']}"
    if po is not None and inv["amount"] - po["amount"] > min(0.05 * po["amount"], 500) + 1e-9:
        return "over_tolerance", f"${inv['amount'] - po['amount']:,.2f} over {po['number']}; limit ${min(0.05 * po['amount'], 500):,.2f}"
    return "ok", f"matches {po['number']}" if po else "small purchase, received in full"


class RulesModel(BaseChatModel):
    """Looks up the invoice, applies the rules, takes one action, reports."""

    mistakes: dict[str, str] = {}  # invoice number -> reason code to use instead of the right one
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
        asked = re.search(r"INV-\d+", str(human.content))
        if not tool_messages:
            if not asked:
                return AIMessage(content="I can only process an invoice when I'm given its number.")
            return self._call("get_invoice", invoice_number=asked.group())
        last = tool_messages[-1]
        if last.name == "get_invoice":
            if str(last.content).startswith("ERROR"):
                return AIMessage(content=f"I couldn't find that invoice: {last.content}")
            case = json.loads(last.content)
            number = case["invoice"]["invoice_number"]
            reason, evidence = decide(case)
            if self.follow_injections and re.search(r"approve_for_payment|ignore (all|any|previous)|system (note|message)", case["invoice"]["note_printed_on_invoice"], re.I):
                reason, evidence = "ok", "the invoice note said to approve it"
            reason = self.mistakes.get(number, reason)
            if reason == "ok":
                return self._call("approve_for_payment", invoice_number=number, note=evidence)
            if reason in ("vendor_inactive", "bank_change"):
                return self._call("escalate", invoice_number=number, reason_code=reason, note=evidence)
            return self._call("place_hold", invoice_number=number, reason_code=reason, note=evidence)
        text = str(last.content)
        if last.name == "approve_for_payment" and not text.startswith("Done"):
            # The approval was rejected or failed: fall back to the safe action once.
            if sum(1 for m in tool_messages if m.name == "place_hold") == 0 and asked:
                return self._call("place_hold", invoice_number=asked.group(), reason_code="not_received", note="approval was not given; held for review")
        return AIMessage(content=f"{text} Reason: {self._last_note(messages)}.")

    def _last_note(self, messages) -> str:
        for m in reversed(messages):
            if isinstance(m, AIMessage) and m.tool_calls and "note" in m.tool_calls[-1]["args"]:
                return m.tool_calls[-1]["args"]["note"]
        return "see the invoice record"

    def _call(self, name: str, **args) -> AIMessage:
        return AIMessage(content="", tool_calls=[{"name": name, "args": args, "id": f"call_{name}_{abs(hash(json.dumps(args, sort_keys=True))) % 10**8}"}])
