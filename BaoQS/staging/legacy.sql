-- Apply with the deployment administrator after db.sql. Personnel directory stays read-only.
CREATE TABLE IF NOT EXISTS baoqs.leave_request (
    id bigserial PRIMARY KEY,
    user_id bigint NOT NULL REFERENCES public.users(id),
    from_day date NOT NULL,
    to_day date NOT NULL,
    location text NOT NULL,
    created_at timestamptz NOT NULL DEFAULT now(),
    CHECK (to_day >= from_day)
);
CREATE TABLE IF NOT EXISTS baoqs.duty_request (
    id bigserial PRIMARY KEY,
    user_id bigint NOT NULL REFERENCES public.users(id),
    from_day date NOT NULL,
    to_day date NOT NULL,
    location text NOT NULL,
    work text NOT NULL,
    created_at timestamptz NOT NULL DEFAULT now(),
    CHECK (to_day >= from_day)
);
CREATE TABLE IF NOT EXISTS baoqs.outing_request (
    id bigserial PRIMARY KEY,
    user_id bigint NOT NULL REFERENCES public.users(id),
    day date NOT NULL,
    from_hour smallint NOT NULL,
    to_hour smallint NOT NULL,
    pass_no text NOT NULL,
    destination text NOT NULL,
    work text NOT NULL,
    created_at timestamptz NOT NULL DEFAULT now(),
    CHECK (from_hour >= 0 AND to_hour <= 23 AND to_hour >= from_hour)
);
CREATE TABLE IF NOT EXISTS baoqs.holiday (
    day date PRIMARY KEY,
    reason text NOT NULL,
    created_by bigint NOT NULL REFERENCES public.users(id)
);
CREATE INDEX IF NOT EXISTS leave_request_user_day ON baoqs.leave_request(user_id, from_day DESC);
CREATE INDEX IF NOT EXISTS duty_request_user_day ON baoqs.duty_request(user_id, from_day DESC);
CREATE INDEX IF NOT EXISTS outing_request_user_day ON baoqs.outing_request(user_id, day DESC);
