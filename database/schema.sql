-- Customer Support Ticket Triage Agent
-- Initial database schema for the synthetic-data POC.

CREATE EXTENSION IF NOT EXISTS vector;

-- 1. Synthetic customer accounts
CREATE TABLE IF NOT EXISTS customers (
    customer_id TEXT PRIMARY KEY,
    full_name TEXT NOT NULL,
    email TEXT NOT NULL UNIQUE,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- 2. Mock customer orders
CREATE TABLE IF NOT EXISTS orders (
    order_id TEXT PRIMARY KEY,
    customer_id TEXT NOT NULL REFERENCES customers(customer_id),
    order_status TEXT NOT NULL CHECK (
        order_status IN (
            'placed', 'shipped', 'delivered',
            'returned', 'cancelled'
        )
    ),
    total_amount NUMERIC(12, 2) NOT NULL CHECK (total_amount >= 0),
    currency TEXT NOT NULL DEFAULT 'INR',
    item_condition TEXT NOT NULL DEFAULT 'new' CHECK (
        item_condition IN ('new', 'opened', 'damaged')
    ),
    ordered_at TIMESTAMPTZ NOT NULL,
    delivered_at TIMESTAMPTZ,
    tracking_number TEXT,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    UNIQUE (order_id, customer_id)
);

CREATE INDEX IF NOT EXISTS idx_orders_customer_id
    ON orders(customer_id);

-- 3. Support users: agents and leads
CREATE TABLE IF NOT EXISTS users (
    user_id TEXT PRIMARY KEY,
    full_name TEXT NOT NULL,
    email TEXT NOT NULL UNIQUE,
    user_role TEXT NOT NULL CHECK (
        user_role IN ('support_agent', 'support_lead')
    ),
    assigned_queue TEXT NOT NULL DEFAULT 'general',
    active BOOLEAN NOT NULL DEFAULT TRUE,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- 4. Support tickets
CREATE TABLE IF NOT EXISTS tickets (
    ticket_id TEXT PRIMARY KEY,
    customer_id TEXT NOT NULL REFERENCES customers(customer_id),
    order_reference TEXT,
    -- Preserve the customer's original order reference for ownership checks.
    customer_provided_order_reference TEXT,
    FOREIGN KEY (order_reference, customer_id)
        REFERENCES orders(order_id, customer_id),
    subject TEXT NOT NULL,
    message TEXT NOT NULL,
    queue_name TEXT NOT NULL DEFAULT 'general',
    ticket_status TEXT NOT NULL DEFAULT 'new' CHECK (
        ticket_status IN (
            'new', 'triaged', 'draft_pending',
            'approval_pending', 'resolved', 'escalated'
        )
    ),
    urgency TEXT CHECK (urgency IN ('low', 'medium', 'high')),
    sentiment TEXT CHECK (
        sentiment IN ('positive', 'neutral', 'negative')
    ),
    intent TEXT,
    triage_reason TEXT,
    draft_reply TEXT,
    draft_citations JSONB NOT NULL DEFAULT '[]'::JSONB,
    assigned_agent_id TEXT REFERENCES users(user_id),
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_tickets_queue_status
    ON tickets(queue_name, ticket_status);

CREATE INDEX IF NOT EXISTS idx_tickets_customer_id
    ON tickets(customer_id);

CREATE INDEX IF NOT EXISTS idx_tickets_assigned_agent
    ON tickets(assigned_agent_id);

-- 5. Knowledge-base articles
CREATE TABLE IF NOT EXISTS help_articles (
    article_id TEXT PRIMARY KEY,
    title TEXT NOT NULL,
    source_name TEXT NOT NULL,
    article_status TEXT NOT NULL DEFAULT 'active' CHECK (
        article_status IN ('active', 'archived')
    ),
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- 6. Article sections and vector embeddings
CREATE TABLE IF NOT EXISTS article_chunks (
    chunk_id BIGSERIAL PRIMARY KEY,
    article_id TEXT NOT NULL REFERENCES help_articles(article_id),
    section_title TEXT NOT NULL,
    content TEXT NOT NULL,
    allowed_roles TEXT[] NOT NULL DEFAULT
        ARRAY['support_agent', 'support_lead']::TEXT[],
    embedding VECTOR(768),
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_article_chunks_article_id
    ON article_chunks(article_id);

-- 7. Human approval requests and decisions
CREATE TABLE IF NOT EXISTS approvals (
    approval_id BIGSERIAL PRIMARY KEY,
    ticket_id TEXT NOT NULL REFERENCES tickets(ticket_id),
    action_type TEXT NOT NULL CHECK (
        action_type IN ('send_reply', 'refund')
    ),
    approval_status TEXT NOT NULL DEFAULT 'pending' CHECK (
        approval_status IN ('pending', 'approved', 'rejected')
    ),
    requested_by TEXT NOT NULL REFERENCES users(user_id),
    decided_by TEXT REFERENCES users(user_id),
    amount NUMERIC(12, 2),
    decision_reason TEXT,
    action_payload JSONB NOT NULL DEFAULT '{}'::JSONB,
    requested_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    decided_at TIMESTAMPTZ,

    CONSTRAINT chk_approval_amount CHECK (
        (action_type = 'refund' AND amount > 0)
        OR
        (action_type = 'send_reply' AND amount IS NULL)
    ),

    CONSTRAINT chk_approval_decision CHECK (
        (approval_status = 'pending'
            AND decided_by IS NULL
            AND decided_at IS NULL)
        OR
        (approval_status IN ('approved', 'rejected')
            AND decided_by IS NOT NULL
            AND decided_at IS NOT NULL)
    )
);

CREATE INDEX IF NOT EXISTS idx_approvals_status
    ON approvals(approval_status);

CREATE INDEX IF NOT EXISTS idx_approvals_ticket
    ON approvals(ticket_id);

-- 8. Audit history
CREATE TABLE IF NOT EXISTS audit_events (
    audit_id BIGSERIAL PRIMARY KEY,
    actor_user_id TEXT REFERENCES users(user_id),
    event_type TEXT NOT NULL,
    ticket_id TEXT REFERENCES tickets(ticket_id),
    details JSONB NOT NULL DEFAULT '{}'::JSONB,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_audit_events_ticket
    ON audit_events(ticket_id);

CREATE INDEX IF NOT EXISTS idx_audit_events_created
    ON audit_events(created_at);
