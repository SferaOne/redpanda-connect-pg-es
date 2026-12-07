-- Демо-схема и данные для PostgreSQL
CREATE TABLE IF NOT EXISTS users (
    id          BIGSERIAL PRIMARY KEY,
    email       TEXT NOT NULL UNIQUE,
    full_name   TEXT NOT NULL,
    created_at  TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    status      TEXT NOT NULL DEFAULT 'active'
);

INSERT INTO users (email, full_name, status) VALUES
    ('alice@example.com',  'Alice Ivanova',  'active'),
    ('bob@example.com',    'Bob Petrov',     'active'),
    ('carol@example.com',  'Carol Sidorova', 'inactive'),
    ('dave@example.com',   'Dave Kozlov',    'active'),
    ('eve@example.com',    'Eve Smirnova',   'active')
ON CONFLICT (email) DO NOTHING;
