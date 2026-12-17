# Summit Ridge Outfitters: return to refund

The same model as `return-to-refund.bpmn`, as text. Lanes are who does the work. A gateway is a decision; the flows leaving it are labelled with the answer.

## Lanes

- Customer
- Warehouse returns desk
- Payments
- Customer service
- Supervisor and specialists

## Steps

| ID | Kind | Lane | Name | Notes |
|---|---|---|---|---|
| START | Start | Customer | Wants to return an item |  |
| T01 | Task | Customer | Submit return request | Online form: the order, how many units, a reason picked from a list, the refund expected, and a free-text message. |
| T02 | Task | Customer service | Send return authorization and label | Issues the RMA number the customer writes on the box. |
| T03 | Task | Customer | Ship the item back |  |
| T04 | Task | Warehouse returns desk | Receive the box, record receipt | By RMA number. Quantity actually in the box. |
| T05 | Task | Warehouse returns desk | Inspect, record condition | resaleable / defective / used / damaged (by the customer). Where the customer's reason and the inspection disagree, the inspection decides. |
| T06 | Task | Customer service | Check where the refund should go | Starts when the inspection is recorded, or 10 days after the label was sent if nothing has arrived. Refunds go to the original payment method only. |
| G01 | Gateway | Customer service | Redirect requested? | A request to send the refund to a different card, account, payment app or gift card is a common fraud method. |
| T07 | Task | Customer service | Check account status | good standing / under review (set by loss prevention) |
| G02 | Gateway | Customer service | Account under review? |  |
| T08 | Task | Customer service | Check for a duplicate return | Units already refunded on the order plus the units in this request, against the units bought. |
| G03 | Gateway | Customer service | Already refunded? |  |
| T09 | Task | Customer service | Check eligibility | Final sale, and the return window: 60 days from delivery to request, 90 for Summit Club members. Defective and damaged-in-shipping items are exempt from both. |
| G04 | Gateway | Customer service | Final sale, not exempt? |  |
| G05 | Gateway | Customer service | Inside the window? | Or exempt. The request date counts, not the date the box arrives. |
| T10 | Task | Customer service | Match request to inspection | The request, the order and the inspection record. |
| G06 | Gateway | Customer service | Received in full? | We refund after the item is back, and only for the quantity received. A carrier's tracking status is not an inspection. |
| G07 | Gateway | Customer service | Condition acceptable? | Resaleable or defective. |
| G08 | Gateway | Customer service | Amount within what is owed? | Price paid per unit, after promotions, times units returned. Original shipping only for defective or damaged-in-shipping items. |
| T11 | Task | Customer service | Approve refund | Irreversible once payments has sent it. |
| T12 | Task | Payments | Issue refund to original payment method | Money leaves the company. |
| T13 | Task | Customer service | Notify customer, close the request |  |
| T14 | Task | Warehouse returns desk | Restock, return to supplier or dispose | By condition. Defective items go back to the manufacturer under its warranty agreement. |
| E01 | End | Warehouse returns desk | Return closed |  |
| T15 | Task | Customer service | Place on hold, record reason | Reasons: duplicate, final sale, outside window, not returned, condition, over amount. |
| T16 | Task | Supervisor and specialists | Verify identity (redirect request) | The supervisor verifies the customer's identity through contact details already on file. The refund still goes to the original payment method unless that method no longer exists. |
| T17 | Task | Supervisor and specialists | Review account history | The supervisor decides whether this return is part of a pattern of abuse. |
| T18 | Task | Supervisor and specialists | Resolve hold with the customer | A specialist explains, and may offer the warranty route, a partial credit or a corrected amount. Only a specialist or the supervisor may release a hold, and the release must say how it was resolved. |
| E02 | End | Supervisor and specialists | Return declined | Outside the policy, a true duplicate, or a fraudulent request. |

## Flows

| From | To | When |
|---|---|---|
| START Wants to return an item | T01 Submit return request |  |
| T01 Submit return request | T02 Send return authorization and label |  |
| T02 Send return authorization and label | T03 Ship the item back |  |
| T03 Ship the item back | T04 Receive the box, record receipt |  |
| T04 Receive the box, record receipt | T05 Inspect, record condition |  |
| T05 Inspect, record condition | T06 Check where the refund should go |  |
| T06 Check where the refund should go | G01 Redirect requested? |  |
| G01 Redirect requested? | T07 Check account status | no |
| G01 Redirect requested? | T16 Verify identity (redirect request) | yes |
| T07 Check account status | G02 Account under review? |  |
| G02 Account under review? | T08 Check for a duplicate return | no |
| G02 Account under review? | T17 Review account history | yes |
| T08 Check for a duplicate return | G03 Already refunded? |  |
| G03 Already refunded? | T09 Check eligibility | no |
| G03 Already refunded? | T15 Place on hold, record reason | yes |
| T09 Check eligibility | G04 Final sale, not exempt? |  |
| G04 Final sale, not exempt? | G05 Inside the window? | no |
| G04 Final sale, not exempt? | T15 Place on hold, record reason | yes |
| G05 Inside the window? | T10 Match request to inspection | yes |
| G05 Inside the window? | T15 Place on hold, record reason | no |
| T10 Match request to inspection | G06 Received in full? |  |
| G06 Received in full? | G07 Condition acceptable? | yes |
| G06 Received in full? | T15 Place on hold, record reason | no |
| G07 Condition acceptable? | G08 Amount within what is owed? | yes |
| G07 Condition acceptable? | T15 Place on hold, record reason | no |
| G08 Amount within what is owed? | T11 Approve refund | yes |
| G08 Amount within what is owed? | T15 Place on hold, record reason | no |
| T11 Approve refund | T12 Issue refund to original payment method |  |
| T12 Issue refund to original payment method | T13 Notify customer, close the request |  |
| T13 Notify customer, close the request | T14 Restock, return to supplier or dispose |  |
| T14 Restock, return to supplier or dispose | E01 Return closed |  |
| T15 Place on hold, record reason | T18 Resolve hold with the customer |  |
| T18 Resolve hold with the customer | T09 Check eligibility | resolved |
| T18 Resolve hold with the customer | E02 Return declined | declined |
| T16 Verify identity (redirect request) | T07 Check account status | verified |
| T16 Verify identity (redirect request) | E02 Return declined | not verified |
| T17 Review account history | T08 Check for a duplicate return | cleared |
| T17 Review account history | E02 Return declined | abuse confirmed |
