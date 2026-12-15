-- Daily Brew SQLite Schema
-- Covers Part B (Answer Cache) and Part C (Orders & Support Tickets)

CREATE TABLE IF NOT EXISTS orders (
    order_id TEXT PRIMARY KEY,
    customer_phone TEXT NOT NULL,
    customer_name TEXT NOT NULL,
    created_at TEXT NOT NULL,
    shipped_at TEXT,
    status TEXT NOT NULL CHECK (status IN ('packed', 'shipped', 'delivered', 'returned')),
    courier TEXT,
    awb TEXT,
    pincode TEXT NOT NULL,
    items TEXT NOT NULL,
    total REAL NOT NULL
);

CREATE TABLE IF NOT EXISTS tickets (
    ticket_id TEXT PRIMARY KEY,
    customer_phone TEXT NOT NULL,
    created_at TEXT NOT NULL,
    channel TEXT NOT NULL,
    message TEXT NOT NULL,
    status TEXT NOT NULL CHECK (status IN ('open', 'closed'))
);

CREATE TABLE IF NOT EXISTS answer_cache (
    cache_key TEXT PRIMARY KEY,
    normalized_question TEXT NOT NULL,
    country TEXT NOT NULL,
    kb_version TEXT NOT NULL,
    model_name TEXT NOT NULL,
    answer TEXT NOT NULL,
    retrieved_ids TEXT NOT NULL,
    route_reason TEXT NOT NULL,
    hit_count INTEGER NOT NULL DEFAULT 0,
    created_at REAL NOT NULL,
    expires_at REAL NOT NULL
);

-- Indexes for Part C fast lookups and warning queries
CREATE INDEX IF NOT EXISTS idx_orders_customer_phone ON orders(customer_phone);
CREATE INDEX IF NOT EXISTS idx_orders_awb ON orders(awb);
CREATE INDEX IF NOT EXISTS idx_orders_created_at ON orders(created_at DESC);
CREATE INDEX IF NOT EXISTS idx_orders_phone_created ON orders(customer_phone, created_at DESC);
CREATE INDEX IF NOT EXISTS idx_orders_status_shipped ON orders(status, shipped_at);

CREATE INDEX IF NOT EXISTS idx_tickets_customer_phone ON tickets(customer_phone);
CREATE INDEX IF NOT EXISTS idx_tickets_status ON tickets(status);
CREATE INDEX IF NOT EXISTS idx_tickets_phone_status ON tickets(customer_phone, status);
CREATE INDEX IF NOT EXISTS idx_tickets_status_phone ON tickets(status, customer_phone);

-- Index for Part B cache expiration cleanup
CREATE INDEX IF NOT EXISTS idx_cache_expires_at ON answer_cache(expires_at);
