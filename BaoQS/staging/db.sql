CREATE SCHEMA IF NOT EXISTS baoqs;
CREATE TABLE IF NOT EXISTS baoqs.identities (
    issuer text NOT NULL,
    subject text NOT NULL,
    user_id integer NOT NULL UNIQUE,
    PRIMARY KEY (issuer, subject)
);
CREATE TABLE IF NOT EXISTS baoqs.reports (
    unit_id integer NOT NULL,
    day date NOT NULL,
    unit_name text NOT NULL,
    reporter_id integer NOT NULL,
    reporter_name text NOT NULL,
    revision integer NOT NULL DEFAULT 1,
    updated_at timestamptz NOT NULL DEFAULT now(),
    PRIMARY KEY (unit_id, day)
);
CREATE TABLE IF NOT EXISTS baoqs.entries (
    unit_id integer NOT NULL,
    day date NOT NULL,
    user_id integer NOT NULL,
    name text NOT NULL,
    username text NOT NULL,
    status text NOT NULL CHECK(status IN ('present','waiting','maternity','leave','sick','duty','study','unexplained')),
    location text NOT NULL DEFAULT '',
    absent_from date,
    absent_to date,
    PRIMARY KEY (unit_id, day, user_id),
    UNIQUE (day, user_id),
    CHECK (absent_to IS NULL OR absent_from IS NULL OR absent_to >= absent_from),
    FOREIGN KEY (unit_id, day) REFERENCES baoqs.reports(unit_id, day) ON DELETE CASCADE
);
CREATE INDEX IF NOT EXISTS entries_day_status ON baoqs.entries(day,status);
ALTER TABLE baoqs.entries ADD COLUMN IF NOT EXISTS location text NOT NULL DEFAULT '';
ALTER TABLE baoqs.entries ADD COLUMN IF NOT EXISTS absent_from date;
ALTER TABLE baoqs.entries ADD COLUMN IF NOT EXISTS absent_to date;
ALTER TABLE baoqs.entries DROP CONSTRAINT IF EXISTS entries_absent_range_check;
ALTER TABLE baoqs.entries ADD CONSTRAINT entries_absent_range_check
    CHECK (absent_to IS NULL OR absent_from IS NULL OR absent_to >= absent_from);
CREATE INDEX IF NOT EXISTS entries_user_day ON baoqs.entries(user_id, day DESC);
CREATE TABLE IF NOT EXISTS baoqs.admins (
    user_id integer PRIMARY KEY REFERENCES public.users(id) ON DELETE CASCADE
);
ALTER TABLE baoqs.admins ADD COLUMN IF NOT EXISTS is_superadmin boolean NOT NULL DEFAULT false;
