import json
import time

from staging.auth import AuthSettings, _b64, _sign, read_session, validate_csrf


def settings():
    return AuthSettings("https://sso.example", "baoqs", "secret", "https://app.example/auth/callback", "session-secret")


def request_with_cookie(cookie_header: str):
    from starlette.requests import Request
    return Request({"type": "http", "method": "GET", "path": "/", "headers": [(b"cookie", cookie_header.encode())], "query_string": b"", "server": ("test", 443), "scheme": "https", "client": ("test", 1)})


def test_session_contains_only_subject_and_issuer_and_reads():
    payload = _b64(json.dumps({"sub": "subject-1", "iss": "https://sso.example", "exp": int(time.time()) + 60}).encode())
    request = request_with_cookie("baoqs_session=" + payload + "." + _sign(payload, "session-secret"))
    assert read_session(request, settings()) == {"issuer": "https://sso.example", "subject": "subject-1"}
    assert "username" not in payload and "unit_id" not in payload


def test_session_rejects_tamper_and_expiry():
    payload = _b64(json.dumps({"sub": "s", "iss": "https://sso.example", "exp": int(time.time()) - 1}).encode())
    request = request_with_cookie("baoqs_session=" + payload + ".bad")
    assert read_session(request, settings()) is None


def test_csrf_requires_exact_cookie_value():
    request = request_with_cookie("baoqs_csrf=token-123")
    assert validate_csrf(request, "token-123")
    assert not validate_csrf(request, "token-124")
