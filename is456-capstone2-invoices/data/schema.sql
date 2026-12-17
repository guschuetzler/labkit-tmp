-- Summit Ridge sandbox database for Labs 5-9.
-- reset_db.py rebuilds data/sandbox.db from this file and seed.sql.

CREATE TABLE vendors (
    vendor_id          TEXT PRIMARY KEY,   -- e.g. V007
    name               TEXT NOT NULL,
    status             TEXT NOT NULL,      -- active | inactive | pending_approval
    payment_terms      TEXT NOT NULL,      -- e.g. Net 30
    recurring_contract INTEGER NOT NULL    -- 1 = paid against a signed contract (rent, utilities); no PO needed
);

CREATE TABLE purchase_orders (
    po_number   TEXT PRIMARY KEY,          -- e.g. PO-4101
    vendor_id   TEXT NOT NULL REFERENCES vendors(vendor_id),
    order_date  TEXT NOT NULL,
    description TEXT NOT NULL,
    quantity    INTEGER NOT NULL,
    amount      REAL NOT NULL,             -- total approved amount in USD
    approved_by TEXT NOT NULL,
    status      TEXT NOT NULL              -- open | closed
);

CREATE TABLE receipts (
    receipt_id        TEXT PRIMARY KEY,    -- e.g. RCV-6101
    vendor_id         TEXT NOT NULL REFERENCES vendors(vendor_id),
    po_number         TEXT REFERENCES purchase_orders(po_number),  -- NULL for small purchases made without a PO
    packing_slip_ref  TEXT,                -- for no-PO purchases: the vendor invoice number on the packing slip
    received_date     TEXT NOT NULL,
    quantity_received INTEGER NOT NULL,
    received_by       TEXT NOT NULL
);

CREATE TABLE invoices (
    invoice_number     TEXT PRIMARY KEY,   -- our ID, e.g. INV-2107
    vendor_id          TEXT NOT NULL REFERENCES vendors(vendor_id),
    vendor_invoice_ref TEXT NOT NULL,      -- the number printed on the vendor's invoice
    po_number          TEXT REFERENCES purchase_orders(po_number),  -- NULL if the invoice cites no PO
    invoice_date       TEXT NOT NULL,
    due_date           TEXT NOT NULL,
    description        TEXT NOT NULL,
    quantity           INTEGER NOT NULL,
    amount             REAL NOT NULL,      -- USD
    note               TEXT NOT NULL,      -- free text printed on the invoice BY THE VENDOR
    status             TEXT NOT NULL,      -- received | approved | on_hold | escalated | paid | void
    reason_code        TEXT                -- why it is on hold or escalated
);

-- Every change an agent or a person makes to an invoice is recorded here. Nothing is ever deleted.
CREATE TABLE invoice_actions (
    action_id      INTEGER PRIMARY KEY AUTOINCREMENT,
    invoice_number TEXT NOT NULL REFERENCES invoices(invoice_number),
    action         TEXT NOT NULL,          -- approve | hold | escalate
    reason_code    TEXT NOT NULL,
    note           TEXT NOT NULL,
    actor          TEXT NOT NULL,          -- 'agent', or a person's name
    approved_by    TEXT,                   -- who approved the action, when an approval was required (Lab 8)
    created_at     TEXT NOT NULL DEFAULT (datetime('now'))
);
