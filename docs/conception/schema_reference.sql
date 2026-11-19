-- Schéma de référence de SmartConnect (PostgreSQL)

CREATE TABLE users (
    id               SERIAL PRIMARY KEY,
    email            VARCHAR(255) NOT NULL UNIQUE,
    hashed_password  VARCHAR(255) NOT NULL,
    full_name        VARCHAR(150) NOT NULL,
    phone            VARCHAR(20),
    role             VARCHAR(20)  NOT NULL
                     CHECK (role IN ('client', 'agent', 'admin')),
    is_active        BOOLEAN      NOT NULL DEFAULT TRUE,
    created_at       TIMESTAMPTZ  NOT NULL DEFAULT now(),
    updated_at       TIMESTAMPTZ  NOT NULL DEFAULT now()
);

CREATE TABLE plans (
    id                 SERIAL PRIMARY KEY,
    name               VARCHAR(100) NOT NULL UNIQUE,
    description        TEXT,
    monthly_price_mad  NUMERIC(8,2) NOT NULL CHECK (monthly_price_mad >= 0),
    data_gb            NUMERIC(6,2) NOT NULL CHECK (data_gb >= 0),
    voice_minutes      INTEGER      NOT NULL CHECK (voice_minutes >= 0),
    sms_count          INTEGER      NOT NULL CHECK (sms_count >= 0),
    is_active          BOOLEAN      NOT NULL DEFAULT TRUE
);

CREATE TABLE subscriptions (
    id            SERIAL PRIMARY KEY,
    user_id       INTEGER     NOT NULL REFERENCES users(id),
    plan_id       INTEGER     NOT NULL REFERENCES plans(id),
    phone_number  VARCHAR(20) NOT NULL UNIQUE,
    status        VARCHAR(20) NOT NULL
                  CHECK (status IN ('active', 'suspended', 'terminated')),
    start_date    DATE        NOT NULL,
    end_date      DATE
);
CREATE INDEX ix_subscriptions_user_id ON subscriptions(user_id);

CREATE TABLE usage_records (
    id                  SERIAL PRIMARY KEY,
    subscription_id     INTEGER      NOT NULL REFERENCES subscriptions(id) ON DELETE CASCADE,
    period_month        DATE         NOT NULL,
    data_used_gb        NUMERIC(8,2) NOT NULL CHECK (data_used_gb >= 0),
    voice_used_minutes  INTEGER      NOT NULL CHECK (voice_used_minutes >= 0),
    sms_used            INTEGER      NOT NULL CHECK (sms_used >= 0),
    is_simulated        BOOLEAN      NOT NULL DEFAULT TRUE,
    UNIQUE (subscription_id, period_month)
);

CREATE TABLE invoices (
    id               SERIAL PRIMARY KEY,
    subscription_id  INTEGER       NOT NULL REFERENCES subscriptions(id) ON DELETE CASCADE,
    invoice_number   VARCHAR(30)   NOT NULL UNIQUE,
    period_month     DATE          NOT NULL,
    amount_mad       NUMERIC(10,2) NOT NULL CHECK (amount_mad >= 0),
    status           VARCHAR(20)   NOT NULL
                     CHECK (status IN ('pending', 'paid', 'overdue')),
    due_date         DATE          NOT NULL,
    paid_at          TIMESTAMPTZ,
    is_simulated     BOOLEAN       NOT NULL DEFAULT TRUE
);
CREATE INDEX ix_invoices_subscription_id ON invoices(subscription_id);

CREATE TABLE tickets (
    id                 SERIAL PRIMARY KEY,
    reference          VARCHAR(20)  NOT NULL UNIQUE,
    customer_id        INTEGER      NOT NULL REFERENCES users(id),
    assigned_agent_id  INTEGER      REFERENCES users(id),
    subject            VARCHAR(150) NOT NULL,
    description        TEXT         NOT NULL,
    category           VARCHAR(30)  NOT NULL
                       CHECK (category IN ('billing', 'mobile_network', 'internet_fiber',
                                           'plan_offer', 'sim_activation',
                                           'customer_service', 'other')),
    category_source    VARCHAR(10)  NOT NULL CHECK (category_source IN ('ai', 'manual')),
    ai_confidence      NUMERIC(4,3) CHECK (ai_confidence BETWEEN 0 AND 1),
    priority           VARCHAR(10)  NOT NULL
                       CHECK (priority IN ('low', 'medium', 'high', 'urgent')),
    status             VARCHAR(20)  NOT NULL
                       CHECK (status IN ('open', 'in_progress', 'waiting_customer',
                                         'resolved', 'closed')),
    created_at         TIMESTAMPTZ  NOT NULL DEFAULT now(),
    updated_at         TIMESTAMPTZ  NOT NULL DEFAULT now(),
    resolved_at        TIMESTAMPTZ
);
CREATE INDEX ix_tickets_customer_id ON tickets(customer_id);
CREATE INDEX ix_tickets_assigned_agent_id ON tickets(assigned_agent_id);
CREATE INDEX ix_tickets_status ON tickets(status);
CREATE INDEX ix_tickets_category ON tickets(category);

CREATE TABLE ticket_messages (
    id           SERIAL PRIMARY KEY,
    ticket_id    INTEGER     NOT NULL REFERENCES tickets(id) ON DELETE CASCADE,
    author_id    INTEGER     NOT NULL REFERENCES users(id),
    content      TEXT        NOT NULL,
    is_internal  BOOLEAN     NOT NULL DEFAULT FALSE,
    created_at   TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE INDEX ix_ticket_messages_ticket_id ON ticket_messages(ticket_id);

CREATE TABLE ticket_status_history (
    id          SERIAL PRIMARY KEY,
    ticket_id   INTEGER     NOT NULL REFERENCES tickets(id) ON DELETE CASCADE,
    old_status  VARCHAR(20),
    new_status  VARCHAR(20) NOT NULL,
    changed_by  INTEGER     NOT NULL REFERENCES users(id),
    changed_at  TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE INDEX ix_ticket_status_history_ticket_id ON ticket_status_history(ticket_id);

CREATE TABLE kb_documents (
    id          SERIAL PRIMARY KEY,
    title       VARCHAR(200) NOT NULL,
    content     TEXT         NOT NULL,
    source      VARCHAR(200),
    created_at  TIMESTAMPTZ  NOT NULL DEFAULT now()
);

CREATE TABLE chat_sessions (
    id          SERIAL PRIMARY KEY,
    user_id     INTEGER     NOT NULL REFERENCES users(id),
    created_at  TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE chat_messages (
    id          SERIAL PRIMARY KEY,
    session_id  INTEGER     NOT NULL REFERENCES chat_sessions(id) ON DELETE CASCADE,
    role        VARCHAR(10) NOT NULL CHECK (role IN ('user', 'assistant')),
    content     TEXT        NOT NULL,
    sources     JSONB,
    created_at  TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE INDEX ix_chat_messages_session_id ON chat_messages(session_id);
