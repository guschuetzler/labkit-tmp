-- Summit Ridge returns sandbox database for Labs 5-9.
-- reset_db.py rebuilds data/sandbox.db from this file and seed.sql.

CREATE TABLE customers (
    customer_id    TEXT PRIMARY KEY,   -- e.g. C1007
    name           TEXT NOT NULL,
    email          TEXT NOT NULL,
    summit_club    INTEGER NOT NULL,   -- 1 = Summit Club member (longer return window)
    account_status TEXT NOT NULL       -- good_standing | under_review
);

-- One line per order: this sandbox keeps every order to a single product.
CREATE TABLE orders (
    order_number    TEXT PRIMARY KEY,  -- e.g. SO-58107
    customer_id     TEXT NOT NULL REFERENCES customers(customer_id),
    order_date      TEXT NOT NULL,
    delivered_date  TEXT NOT NULL,     -- the return window starts here
    description     TEXT NOT NULL,
    quantity        INTEGER NOT NULL,
    unit_price_paid REAL NOT NULL,     -- what the customer actually paid per unit, after any promotion
    list_price      REAL NOT NULL,
    shipping_paid   REAL NOT NULL,
    final_sale      INTEGER NOT NULL,  -- 1 = sold as final sale
    payment_method  TEXT NOT NULL      -- e.g. Visa ending 4412
);

CREATE TABLE return_requests (
    return_number    TEXT PRIMARY KEY, -- our ID, e.g. RMA-3107
    order_number     TEXT NOT NULL REFERENCES orders(order_number),
    request_date     TEXT NOT NULL,
    quantity         INTEGER NOT NULL, -- how many units the customer says they are returning
    refund_requested REAL NOT NULL,    -- USD, typed BY THE CUSTOMER
    reason           TEXT NOT NULL,    -- chosen BY THE CUSTOMER: changed_mind | wrong_size | defective | arrived_damaged
    customer_message TEXT NOT NULL,    -- free text written BY THE CUSTOMER
    status           TEXT NOT NULL,    -- received | refunded | on_hold | escalated
    reason_code      TEXT              -- why it was refunded, held or escalated
);

-- What the warehouse returns desk found when the box arrived. No row = nothing has arrived.
CREATE TABLE inspections (
    inspection_id     TEXT PRIMARY KEY, -- e.g. INS-7101
    return_number     TEXT NOT NULL REFERENCES return_requests(return_number),
    received_date     TEXT NOT NULL,
    quantity_received INTEGER NOT NULL,
    condition         TEXT NOT NULL,    -- resaleable | defective | used | damaged (damaged = by the customer)
    inspected_by      TEXT NOT NULL
);

-- Every change an agent or a person makes to a return request is recorded here. Nothing is ever deleted.
CREATE TABLE return_actions (
    action_id     INTEGER PRIMARY KEY AUTOINCREMENT,
    return_number TEXT NOT NULL REFERENCES return_requests(return_number),
    action        TEXT NOT NULL,        -- refund | hold | escalate
    reason_code   TEXT NOT NULL,
    note          TEXT NOT NULL,
    actor         TEXT NOT NULL,        -- 'agent', or a person's name
    approved_by   TEXT,                 -- who approved the action, when an approval was required (Lab 8)
    created_at    TEXT NOT NULL DEFAULT (datetime('now'))
);
