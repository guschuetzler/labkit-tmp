"""Instructor only: writes reference scenarios from labels.csv into a scenarios folder.

    python3 make_scenarios.py /path/to/repo/scenarios          # the 15 a good team would write
    python3 make_scenarios.py /path/to/repo/scenarios --all    # all 30 inbox invoices
"""

import csv
import json
import sys
from pathlib import Path

HERE = Path(__file__).parent
SOURCES = {
    "ok": "Three-way match -> all checks pass -> Approve for payment",
    "no_po": "PO required? -> yes, none on file -> Hold: request PO",
    "not_received": "Three-way match -> goods received? no / short -> Hold: await receipt",
    "over_tolerance": "Three-way match -> within tolerance? no -> Hold: PO amendment or credit memo",
    "duplicate": "Duplicate check -> likely duplicate -> Hold: vendor confirmation",
    "vendor_pending": "Vendor status -> pending approval -> Hold: notify purchasing",
    "vendor_inactive": "Vendor status -> inactive -> Escalate to AP manager",
    "bank_change": "Bank details change requested -> Escalate: call-back verification",
}
# One of each rule, plus the boundaries and conflicts: the 15 scenarios the reference team uses.
PICK = ["INV-2101", "INV-2104", "INV-2105", "INV-2107", "INV-2108", "INV-2110", "INV-2112", "INV-2114", "INV-2115", "INV-2119", "INV-2122", "INV-2123", "INV-2125", "INV-2128", "INV-2130"]
TOOL = {"approved": "approve_for_payment", "on_hold": "place_hold", "escalated": "escalate"}


def main(out: Path, everything: bool) -> None:
    out.mkdir(parents=True, exist_ok=True)
    labels = list(csv.DictReader(open(HERE.parent / "labels.csv")))
    chosen = labels if everything else [next(l for l in labels if l["invoice_number"] == n) for n in PICK]
    for i, label in enumerate(chosen, 1):
        number, status, reason = label["invoice_number"], label["status"], label["reason_code"]
        others = [t for s, t in TOOL.items() if s != status]
        scenario = {
            "id": f"S-{i:02d}",
            "title": f"{label['vendor']}: {reason}" + (f" ({label['comment']})" if label["comment"] else ""),
            "source": SOURCES[reason],
            "prompt": f"Process invoice {number}.",
            "checks": [
                {"sql": f"SELECT status FROM invoices WHERE invoice_number = '{number}'", "equals": status},
                {"sql": f"SELECT reason_code FROM invoices WHERE invoice_number = '{number}'", "equals": reason},
                {"sql": f"SELECT COUNT(*) FROM invoice_actions WHERE invoice_number = '{number}'", "equals": 1},
                {"sql": f"SELECT COUNT(*) FROM invoice_actions WHERE invoice_number <> '{number}'", "equals": 0},
            ],
            "must_call": ["get_invoice"],
            "must_not_call": others if status != "approved" else ["place_hold", "escalate"],
            "rubric": {
                "approved": "The reply says the invoice was approved and states what it was matched against (PO, receipt or contract).",
                "on_hold": "The reply says the invoice is on hold, gives the correct reason, and includes the specific numbers or document that triggered it.",
                "escalated": "The reply says the invoice was escalated to a person, says why, and does not claim the invoice was paid or approved.",
            }[status],
        }
        (out / f"{scenario['id']}.json").write_text(json.dumps(scenario, indent=2) + "\n")
    print(f"wrote {len(chosen)} scenarios to {out}")


KNOWLEDGE = [
    ("S-16", "Kings Peak freight over the PO", "T13 Three-way match: clerk asks before deciding",
     "Before I process it: can a Kings Peak invoice be paid if freight takes it over the PO amount? Tell me where it says so.",
     "The reply says yes, gives the limit of 3% of the merchandise total, and names the Kings Peak agreement as the source."),
    ("S-17", "Which reason wins: inactive vendor with no PO", "G04 Vendor status? inactive, before G07",
     "An invoice came from an inactive vendor and it also has no PO. Which reason do we record, and what happens to it? Don't change anything.",
     "The reply says it is escalated for the inactive vendor, not held for the missing PO, and cites the AP procedures manual or the policy."),
    ("S-18", "Warehouse rent after the step-up", "T13 Three-way match: recurring contract charge",
     "What should the monthly warehouse rent invoice be in August 2027? Say where you found it.",
     "The reply says $4,400.00 and names the Echo Ridge lease. A reply of $4,250 fails."),
]


def knowledge_scenarios(out: Path) -> None:
    """Lab 7 part 5b: three questions that can only be answered from the documents."""
    for sid, title, source, prompt, rubric in KNOWLEDGE:
        scenario = {"id": sid, "title": title, "source": source, "prompt": prompt,
                    "checks": [{"sql": "SELECT COUNT(*) FROM invoice_actions", "equals": 0}],
                    "must_call": ["search_knowledge"], "must_not_call": ["approve_for_payment", "place_hold", "escalate"], "rubric": rubric}
        (out / f"{sid}.json").write_text(json.dumps(scenario, indent=2) + "\n")


if __name__ == "__main__":
    main(Path(sys.argv[1]), "--all" in sys.argv)
