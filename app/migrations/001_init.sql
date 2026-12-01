-- Every business table carries tenant_id: one organisation never sees another.
CREATE TABLE tenants (
    id   TEXT PRIMARY KEY,
    name TEXT NOT NULL
);

CREATE TABLE users (
    id            TEXT PRIMARY KEY,
    tenant_id     TEXT NOT NULL REFERENCES tenants(id),
    email         TEXT NOT NULL UNIQUE,
    password_hash TEXT NOT NULL,
    role          TEXT NOT NULL CHECK (role IN ('employee', 'support', 'admin')),
    departments   TEXT NOT NULL DEFAULT '',
    failed_logins INTEGER NOT NULL DEFAULT 0,
    locked_until  REAL NOT NULL DEFAULT 0
);

CREATE TABLE documents (
    tenant_id    TEXT NOT NULL REFERENCES tenants(id),
    id           TEXT NOT NULL,
    title        TEXT NOT NULL,
    department   TEXT NOT NULL,
    version      INTEGER NOT NULL DEFAULT 1,
    content_hash TEXT NOT NULL,
    updated_at   REAL NOT NULL,
    PRIMARY KEY (tenant_id, id)
);

CREATE TABLE chunks (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    tenant_id   TEXT NOT NULL,
    doc_id      TEXT NOT NULL,
    section     TEXT NOT NULL,
    text        TEXT NOT NULL,
    embedding   TEXT NOT NULL,
    embed_model TEXT NOT NULL,
    FOREIGN KEY (tenant_id, doc_id)
        REFERENCES documents(tenant_id, id) ON DELETE CASCADE
);
CREATE INDEX idx_chunks_doc ON chunks (tenant_id, doc_id);

CREATE TABLE interactions (
    id              TEXT PRIMARY KEY,
    tenant_id       TEXT NOT NULL,
    user_id         TEXT NOT NULL,
    question_masked TEXT NOT NULL,
    status          TEXT NOT NULL,
    model           TEXT NOT NULL,
    prompt_version  TEXT NOT NULL,
    input_tokens    INTEGER NOT NULL,
    output_tokens   INTEGER NOT NULL,
    cost_usd        REAL NOT NULL,
    latency_ms      REAL NOT NULL,
    created_at      REAL NOT NULL
);
CREATE INDEX idx_interactions_tenant_time ON interactions (tenant_id, created_at);

CREATE TABLE feedback (
    interaction_id TEXT NOT NULL REFERENCES interactions(id) ON DELETE CASCADE,
    user_id        TEXT NOT NULL,
    rating         INTEGER NOT NULL CHECK (rating IN (-1, 1)),
    created_at     REAL NOT NULL,
    PRIMARY KEY (interaction_id, user_id)
);

CREATE TABLE tickets (
    id              TEXT PRIMARY KEY,
    tenant_id       TEXT NOT NULL,
    user_id         TEXT NOT NULL,
    title           TEXT NOT NULL,
    body            TEXT NOT NULL,
    category        TEXT NOT NULL,
    status          TEXT NOT NULL DEFAULT 'open',
    idempotency_key TEXT NOT NULL,
    created_at      REAL NOT NULL,
    UNIQUE (tenant_id, user_id, idempotency_key)
);

CREATE TABLE pending_actions (
    token      TEXT PRIMARY KEY,
    tenant_id  TEXT NOT NULL,
    user_id    TEXT NOT NULL,
    tool       TEXT NOT NULL,
    args_json  TEXT NOT NULL,
    expires_at REAL NOT NULL,
    used       INTEGER NOT NULL DEFAULT 0
);

-- Append-only: each row stores the hash of the row before it.
CREATE TABLE audit_log (
    seq        INTEGER PRIMARY KEY AUTOINCREMENT,
    tenant_id  TEXT NOT NULL,
    actor_id   TEXT NOT NULL,
    action     TEXT NOT NULL,
    detail     TEXT NOT NULL,
    created_at REAL NOT NULL,
    prev_hash  TEXT NOT NULL,
    hash       TEXT NOT NULL
);

CREATE TABLE jobs (
    id           INTEGER PRIMARY KEY AUTOINCREMENT,
    tenant_id    TEXT NOT NULL,
    kind         TEXT NOT NULL,
    payload      TEXT NOT NULL,
    status       TEXT NOT NULL DEFAULT 'queued',
    attempts     INTEGER NOT NULL DEFAULT 0,
    max_attempts INTEGER NOT NULL DEFAULT 3,
    run_after    REAL NOT NULL DEFAULT 0,
    locked_at    REAL NOT NULL DEFAULT 0,
    last_error   TEXT NOT NULL DEFAULT '',
    dedupe_key   TEXT NOT NULL,
    UNIQUE (tenant_id, dedupe_key)
);
CREATE INDEX idx_jobs_ready ON jobs (status, run_after);
