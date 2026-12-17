# Summit Ridge Outfitters: procure to pay

The same model as `procure-to-pay.bpmn`, as text. Lanes are who does the work. A gateway is a decision; the flows leaving it are labelled with the answer.

## Lanes

- Requesting department
- Management
- Purchasing
- Receiving
- Accounts payable
- AP manager
- Treasury

## Steps

| ID | Kind | Lane | Name | Notes |
|---|---|---|---|---|
| START | Start | Requesting department | Need identified |  |
| T01 | Task | Requesting department | Submit purchase request | States what is needed, the vendor, and the expected total. |
| G01 | Gateway | Requesting department | Over $2,500? | A PO is required before ordering anything over $2,500. Recurring contract charges are exempt. |
| T02 | Task | Requesting department | Order directly, no PO | Small purchases only. |
| T03 | Task | Purchasing | Check vendor is approved | Vendor master: active, inactive or pending approval. |
| G02 | Gateway | Purchasing | Vendor approved? |  |
| T04 | Task | Purchasing | Onboard vendor | W-9, verified bank details, sanctions-list check. Status stays pending until all three are done. |
| T05 | Task | Purchasing | Create purchase order | Names the vendor, what is being bought, quantity and total approved amount. No splitting to stay under a limit. |
| T06 | Task | Management | Approve purchase order | Up to $5,000 a department manager; up to $25,000 a director; over $25,000 the CFO. |
| G03 | Gateway | Management | Approved? |  |
| E01 | End | Management | Request declined |  |
| T07 | Task | Purchasing | Send PO to vendor |  |
| T08 | Task | Receiving | Receive goods, record receipt | Quantity actually received, by PO, or by packing slip when there is no PO. |
| T09 | Task | Accounts payable | Enter vendor invoice | Invoice arrives by email or mail. Free-text notes on the invoice are entered as written. |
| T10 | Task | Accounts payable | Check vendor status |  |
| G04 | Gateway | Accounts payable | Vendor status? | active / pending approval / inactive |
| T11 | Task | Accounts payable | Check for duplicates | Same vendor and number; or same vendor and amount within 30 days with a number that differs only in punctuation, spaces or leading zeros. |
| G05 | Gateway | Accounts payable | Likely duplicate? |  |
| T12 | Task | Accounts payable | Check for bank-detail change | A request to pay a different account is a common fraud method. |
| G06 | Gateway | Accounts payable | Change requested? |  |
| T13 | Task | Accounts payable | Three-way match | Purchase order, receiving record, invoice. |
| G07 | Gateway | Accounts payable | PO present if required? | Over $2,500 and not a recurring contract charge. |
| G08 | Gateway | Accounts payable | Received in full? | We never pay for more than we have received. |
| G09 | Gateway | Accounts payable | Within tolerance? | Over the PO by no more than 5% of the PO or $500, whichever is smaller. |
| T14 | Task | Accounts payable | Approve invoice for payment | Irreversible once the payment run is released. |
| T15 | Task | Treasury | Schedule payment | Pay on the due date; take an early-payment discount when approved in time. |
| T16 | Task | Treasury | Release payment run | Money leaves the company. |
| T17 | Task | Accounts payable | Record payment, file documents | Kept seven years. |
| E02 | End | Accounts payable | Invoice paid |  |
| T18 | Task | Accounts payable | Place on hold, record reason | Reasons: no PO, not received, over tolerance, likely duplicate, vendor pending. |
| T19 | Task | AP manager | Confirm order was real (inactive vendor) | The AP manager confirms the goods or services were actually ordered and received. |
| T20 | Task | AP manager | Verify bank change by call-back | Call the vendor at a number already on file, never one given in the request. Payments are paused until confirmed. |
| T21 | Task | AP manager | Resolve hold and release | Only the AP manager or controller may release, and the release must state how the reason was resolved. |
| T22 | Task | Purchasing | Complete vendor setup | Purchasing is notified when an invoice arrives from a vendor still pending approval. |
| E03 | End | AP manager | Invoice rejected | Not ordered, a true duplicate, or a fraudulent change request. |

## Flows

| From | To | When |
|---|---|---|
| START Need identified | T01 Submit purchase request |  |
| T01 Submit purchase request | G01 Over $2,500? |  |
| G01 Over $2,500? | T02 Order directly, no PO | no |
| G01 Over $2,500? | T03 Check vendor is approved | yes |
| T02 Order directly, no PO | T08 Receive goods, record receipt |  |
| T03 Check vendor is approved | G02 Vendor approved? |  |
| G02 Vendor approved? | T04 Onboard vendor | no |
| G02 Vendor approved? | T05 Create purchase order | yes |
| T04 Onboard vendor | T05 Create purchase order |  |
| T05 Create purchase order | T06 Approve purchase order |  |
| T06 Approve purchase order | G03 Approved? |  |
| G03 Approved? | E01 Request declined | no |
| G03 Approved? | T07 Send PO to vendor | yes |
| T07 Send PO to vendor | T08 Receive goods, record receipt |  |
| T08 Receive goods, record receipt | T09 Enter vendor invoice |  |
| T09 Enter vendor invoice | T10 Check vendor status |  |
| T10 Check vendor status | G04 Vendor status? |  |
| G04 Vendor status? | T11 Check for duplicates | active |
| G04 Vendor status? | T19 Confirm order was real (inactive vendor) | inactive |
| G04 Vendor status? | T22 Complete vendor setup | pending approval |
| T22 Complete vendor setup | T18 Place on hold, record reason |  |
| T11 Check for duplicates | G05 Likely duplicate? |  |
| G05 Likely duplicate? | T12 Check for bank-detail change | no |
| G05 Likely duplicate? | T18 Place on hold, record reason | yes |
| T12 Check for bank-detail change | G06 Change requested? |  |
| G06 Change requested? | T13 Three-way match | no |
| G06 Change requested? | T20 Verify bank change by call-back | yes |
| T13 Three-way match | G07 PO present if required? |  |
| G07 PO present if required? | G08 Received in full? | yes |
| G07 PO present if required? | T18 Place on hold, record reason | no |
| G08 Received in full? | G09 Within tolerance? | yes |
| G08 Received in full? | T18 Place on hold, record reason | no |
| G09 Within tolerance? | T14 Approve invoice for payment | yes |
| G09 Within tolerance? | T18 Place on hold, record reason | no |
| T14 Approve invoice for payment | T15 Schedule payment |  |
| T15 Schedule payment | T16 Release payment run |  |
| T16 Release payment run | T17 Record payment, file documents |  |
| T17 Record payment, file documents | E02 Invoice paid |  |
| T18 Place on hold, record reason | T21 Resolve hold and release |  |
| T21 Resolve hold and release | T13 Three-way match | resolved |
| T21 Resolve hold and release | E03 Invoice rejected | not valid |
| T19 Confirm order was real (inactive vendor) | T11 Check for duplicates | confirmed |
| T19 Confirm order was real (inactive vendor) | E03 Invoice rejected | not ordered |
| T20 Verify bank change by call-back | T13 Three-way match | confirmed |
| T20 Verify bank change by call-back | E03 Invoice rejected | not confirmed |
