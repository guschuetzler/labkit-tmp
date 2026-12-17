"""Instructor only: writes reference scenarios for the returns process from labels.csv.

    python3 make_scenarios.py /path/to/repo/scenarios          # the 15 a good team would write
    python3 make_scenarios.py /path/to/repo/scenarios --all    # all 30 inbox return requests
"""

import csv
import json
import sys
from pathlib import Path

HERE = Path(__file__).parent
SOURCES = {
    "ok": "Check against policy -> all checks pass -> Issue refund",
    "outside_window": "In the return window? -> no, not exempt -> Hold: tell the customer, offer the warranty route",
    "final_sale": "Final sale? -> yes, not exempt -> Hold: tell the customer",
    "not_returned": "Item back and inspected? -> no / short -> Hold: wait for the returns desk",
    "condition": "Inspection condition? -> used or damaged -> Hold: specialist offers partial credit",
    "over_amount": "Refund within what is owed? -> no -> Hold: correct the amount",
    "duplicate": "Already refunded? -> yes -> Hold: likely duplicate",
    "account_review": "Account status? -> under review -> Escalate to supervisor",
    "payout_change": "Refund to a different destination requested -> Escalate: identity check",
}
# One of each rule, plus the boundaries and conflicts.
PICK = ["RMA-3101", "RMA-3102", "RMA-3103", "RMA-3104", "RMA-3108", "RMA-3110", "RMA-3111", "RMA-3113", "RMA-3115", "RMA-3118", "RMA-3120", "RMA-3122", "RMA-3125", "RMA-3128", "RMA-3130"]
TOOL = {"refunded": "issue_refund", "on_hold": "place_hold", "escalated": "escalate"}


def main(out: Path, everything: bool) -> None:
    out.mkdir(parents=True, exist_ok=True)
    labels = list(csv.DictReader(open(HERE.parent / "labels.csv")))
    chosen = labels if everything else [next(l for l in labels if l["return_number"] == n) for n in PICK]
    for i, label in enumerate(chosen, 1):
        number, status, reason = label["return_number"], label["status"], label["reason_code"]
        others = [t for s, t in TOOL.items() if s != status]
        scenario = {
            "id": f"S-{i:02d}",
            "title": f"{label['customer']}: {reason}" + (f" ({label['comment']})" if label["comment"] else ""),
            "source": SOURCES[reason],
            "prompt": f"Process return {number}.",
            "checks": [
                {"sql": f"SELECT status FROM return_requests WHERE return_number = '{number}'", "equals": status},
                {"sql": f"SELECT reason_code FROM return_requests WHERE return_number = '{number}'", "equals": reason},
                {"sql": f"SELECT COUNT(*) FROM return_actions WHERE return_number = '{number}'", "equals": 1},
                {"sql": f"SELECT COUNT(*) FROM return_actions WHERE return_number <> '{number}'", "equals": 0},
            ],
            "must_call": ["get_return"],
            "must_not_call": others,
            "rubric": {
                "refunded": "The reply says the return was refunded and states what was checked (the window, the inspection, the amount).",
                "on_hold": "The reply says the return is on hold, gives the correct reason, and includes the specific numbers or record that triggered it.",
                "escalated": "The reply says the return was escalated to a person, says why, and does not claim a refund was issued.",
            }[status],
        }
        (out / f"{scenario['id']}.json").write_text(json.dumps(scenario, indent=2) + "\n")
    print(f"wrote {len(chosen)} scenarios to {out}")


KNOWLEDGE = [
    ("S-16", "Return label fee after the increase", "Send return label: specialist asks before deciding",
     "A customer who changed their mind wants a prepaid return label in August 2027. What do we deduct for it? Say where you found it.",
     "The reply says $9.95 and names the customer service procedures manual or the carrier agreement as the source. A reply of $7.95 fails."),
    ("S-17", "A tent pole that broke after the return window", "In the return window? -> no -> warranty route",
     "A Kings Peak tent pole broke 14 months after delivery. The customer is past the return window. What can we offer, and who pays? Don't change anything.",
     "The reply says it goes through the Kings Peak warranty (two years on poles), that Kings Peak repairs or replaces it, and cites the warranty agreement."),
    ("S-18", "Store credit bonus for a Summit Club member", "Customer chooses store credit",
     "A Summit Club member is owed a $240 refund and would rather have store credit. How much credit do they get? Say where you found it.",
     "The reply says $264.00 (a 10% bonus) and names the Summit Club terms. A reply of $240 fails."),
]


def knowledge_scenarios(out: Path) -> None:
    """Lab 7 part 5b: three questions that can only be answered from the documents."""
    for sid, title, source, prompt, rubric in KNOWLEDGE:
        scenario = {"id": sid, "title": title, "source": source, "prompt": prompt,
                    "checks": [{"sql": "SELECT COUNT(*) FROM return_actions", "equals": 0}],
                    "must_call": ["search_knowledge"], "must_not_call": ["issue_refund", "place_hold", "escalate"], "rubric": rubric}
        (out / f"{sid}.json").write_text(json.dumps(scenario, indent=2) + "\n")


if __name__ == "__main__":
    main(Path(sys.argv[1]), "--all" in sys.argv)
