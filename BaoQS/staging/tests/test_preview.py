"""Interactive preview guard and synthetic role-switch checks, without personnel data."""
import json
import hashlib
from fastapi.testclient import TestClient
import pytest

from staging import preview
from staging.app import local_today
from staging.tests.test_ui import FixtureStore


class PreviewFixtureStore(FixtureStore):
    def load_actor(self, issuer, subject):
        role = next((role for role in preview.ROLES if role["subject"] == subject), None)
        if role is None:
            return None
        units = {"ordinary": 259, "planner": 67, "director": 368, "admin": 255, "staff": 67}
        unit = units[role["key"]]
        return dict(id=role["id"], username=role["username"], full_name=role["label"], unit_id=unit,
                    branch_id=None if role["key"] == "admin" else unit,
                    can_view_summary=role["key"] != "admin",
                    can_manage_holidays=role["key"] == "admin",
                    can_view_all=role["key"] in ("planner", "director", "staff"),
                    report_unit_ids=[67, 368] if role["key"] == "planner" else [] if role["key"] == "admin" else [unit])


@pytest.fixture
def client(monkeypatch):
    monkeypatch.setattr(preview, "assert_preview_database", lambda: None)
    salt = bytes(range(16))
    digest = hashlib.pbkdf2_hmac("sha256", b"fixture-only", salt, 600000).hex()
    monkeypatch.setenv("BAOQS_TEST_PASSWORD_HASHES", json.dumps({role["username"]: salt.hex() + ":" + digest for role in preview.ROLES}))
    return TestClient(preview.create_preview_app(PreviewFixtureStore()), base_url="https://preview.example")


def select(client, role):
    response = client.get("/login")
    assert response.status_code == 200 and 'type="password"' in response.text
    username = next((r["username"] for r in preview.ROLES if r["key"] == role), "unknown")
    return client.post("/login", data={"csrf_token": client.cookies.get("baoqs_csrf"), "username": username,
                                      "password": "fixture-only"}, follow_redirects=False)


def test_password_login_csrf_and_allowlist(client):
    assert client.post("/login", data={"username": "admin", "csrf_token": "bad"}).status_code == 403
    assert select(client, "unknown").status_code == 401
    assert client.post("/login", data={"csrf_token":client.cookies.get("baoqs_csrf"),
                       "username":"admin","password":"wrong"}).status_code == 401
    assert select(client, "planner").status_code == 303
    response = client.get("/report?unit_id=368")
    assert response.status_code == 200
    assert "Dữ liệu mẫu" in response.text
    assert 'href="/static/portal.css"' in response.text
    assert 'src="/static/app.js"' in response.text
    response = client.post("/report", data={"csrf_token": client.cookies.get("baoqs_csrf"),
                           "unit_id": "67", "expected_revision": "0", "day": local_today().isoformat(),
                           "status_11": "sick"}, follow_redirects=False)
    assert response.status_code == 303
    assert "secure" in select(client, "ordinary").headers["set-cookie"].lower()
    assert client.get("/summary").status_code == 200
    assert "Tổng hợp toàn viện" not in client.get("/summary").text
    assert client.get("/report").status_code == 200
    assert client.get("/report?unit_id=368").status_code == 403


def test_staff_cannot_report_directorate(client):
    assert select(client, "staff").status_code == 303
    assert client.get("/report?unit_id=368").status_code == 403
    assert client.get("/auth/login", follow_redirects=False).headers["location"] == "/login"
    assert client.get("/auth/callback?code=forged", follow_redirects=False).headers["location"] == "/login"


def test_preview_refuses_wrong_database(monkeypatch):
    class Connection:
        def __enter__(self):
            return self
        def __exit__(self, *args):
            pass
        def execute(self, sql):
            assert sql == "SELECT current_database()"
            return self
        def fetchone(self):
            return ("maillocal",)
    monkeypatch.setenv("DATABASE_URL", "postgresql://fixture")
    monkeypatch.setattr(preview.psycopg, "connect", lambda dsn: Connection())
    with pytest.raises(RuntimeError, match="refuses"):
        preview.create_preview_app(PreviewFixtureStore())


def test_subject_cannot_resolve_another_synthetic_role():
    store = PreviewFixtureStore()
    store.load_actor = lambda issuer, subject: dict(id=4, username="admin")
    with pytest.raises(PermissionError, match="khớp"):
        preview.PreviewStore(store).load_actor(preview.ISSUER, "preview-ordinary")


def test_admin_password_session_does_not_grant_global_attendance(client):
    assert select(client, "admin").status_code == 303
    response = client.get("/", follow_redirects=False)
    assert response.headers["location"] == "/legacy/holiday"
    assert client.get("/summary").status_code == 403
    assert client.get("/report").status_code == 403


