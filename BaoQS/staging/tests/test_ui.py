"""UI route checks use synthetic fixtures only and never open the personnel database."""
import json
import time
from datetime import timedelta
from urllib.parse import urlencode

import pytest
from fastapi.testclient import TestClient

from staging import auth
from staging.store import _summary_bounds
from staging.app import create_app, local_today, summary_context


class FixtureStore:
    def __init__(self):
        self.actor = dict(id=1, username="fixture_planner", full_name="Cán bộ mẫu <script>",
                          unit_id=67, branch_id=67, can_view_all=True, can_view_summary=True, can_manage_holidays=False, report_unit_ids=[67, 368])
        self.saved = []
        self.report_rows = []
        self.conflict = False

    def bind_identity(self, *args):
        return self.actor

    def bind_oidc_username(self, username):
        return self.actor if username.casefold() == self.actor["username"].casefold() else None

    def load_shared_actor(self, user_id, username):
        return self.actor if (user_id, username) == (self.actor["id"], self.actor["username"]) else None

    def load_actor(self, issuer, subject):
        return self.actor if subject == "fixture" else None

    @staticmethod
    def fixture_units():
        return [dict(id=67, name="Phòng Tham mưu", parent_id=None, branch_id=67, requires_report=True, roster_size=2),
                dict(id=368, name="Ban Giám đốc", parent_id=None, branch_id=368, requires_report=True, roster_size=1),
                dict(id=259, name="Viện Công nghệ thông tin", parent_id=None, branch_id=259, requires_report=False, roster_size=0),
                dict(id=430, name="Phòng A trực thuộc Viện CNTT", parent_id=259, branch_id=259, requires_report=True, roster_size=3),
                dict(id=431, name="Ban A1 trực thuộc Phòng A", parent_id=430, branch_id=259, requires_report=True, roster_size=2),
                dict(id=432, name="Phòng B trực thuộc Viện CNTT", parent_id=259, branch_id=259, requires_report=True, roster_size=4),
                dict(id=23, name="Đơn vị ngoài phạm vi", parent_id=None, branch_id=23, requires_report=True, roster_size=1)]

    def directory(self, actor):
        units = self.fixture_units()
        if actor["can_view_all"]:
            visible = units
        elif actor["can_view_summary"]:
            identifiers = {actor["unit_id"]}
            while True:
                expanded = identifiers | {unit["id"] for unit in units if unit["parent_id"] in identifiers}
                if expanded == identifiers:
                    break
                identifiers = expanded
            visible = [unit for unit in units if unit["id"] in identifiers]
        else:
            visible = []
        return dict(units=visible, report_units=[unit for unit in units if unit["id"] in actor["report_unit_ids"]])

    def get_report(self, actor, unit_id, day=None):
        if int(unit_id) not in actor["report_unit_ids"]:
            raise PermissionError("Không có quyền báo đơn vị này.")
        unit_name = next(unit["name"] for unit in self.fixture_units() if unit["id"] == int(unit_id))
        return dict(unit_id=int(unit_id), unit_name=unit_name, day=day or local_today(),
                    roster=[dict(user_id=11, name="Cán bộ mẫu", username="fixture", status="present")],
                    report=None, history=[])

    def save_report(self, actor, unit_id, entries, day=None, expected_revision=None):
        self.get_report(actor, unit_id, day)
        if self.conflict or expected_revision != 0:
            raise ValueError("Báo cáo đã được cập nhật bởi người khác. Vui lòng tải lại.")
        if entries != [{"user_id": 11, "status": "sick"}] or day != local_today():
            raise ValueError("Danh sách cán bộ hoặc ngày không hợp lệ.")
        self.saved.append(entries)

    def summary(self, actor, day, period, unit_id=None, month=None, start=None, end=None, page=1):
        if not actor["can_view_summary"]:
            raise PermissionError("Không có quyền xem tổng hợp.")
        start, exclusive_end = _summary_bounds(day, period, month, start, end)
        end = exclusive_end - timedelta(days=1)
        units = self.directory(actor)["units"]
        if unit_id:
            if not any(str(unit["id"]) == str(unit_id) for unit in units):
                raise PermissionError("Đơn vị ngoài phạm vi.")
            identifiers = {int(unit_id)}
            while True:
                expanded = identifiers | {unit["id"] for unit in units if unit["parent_id"] in identifiers}
                if expanded == identifiers:
                    break
                identifiers = expanded
            units = [unit for unit in units if unit["id"] in identifiers]
        names = {unit["id"]: unit["name"] for unit in self.fixture_units()}
        branches = list(dict.fromkeys(unit["branch_id"] for unit in units))
        groups = [dict(id=branch, name=names[branch], unit_ids=[unit["id"] for unit in units if unit["branch_id"] == branch]) for branch in branches]
        direct = next((unit for unit in units if unit["requires_report"]), None)
        absences = [] if direct is None else [
            dict(unit_id=direct["id"], unit_name=direct["name"], day=start, user_id=11, name="Cán bộ mẫu", username="fixture", status="sick"),
            dict(unit_id=direct["id"], unit_name=direct["name"], day=start + timedelta(days=1), user_id=11, name="Cán bộ mẫu", username="fixture", status="sick"),
        ]
        absences = [row for row in absences if start <= row["day"] <= end]
        return dict(start=start, end=end, units=units, groups=groups, reports=list(self.report_rows), unreported=[], absences=absences)

    def daily_overview(self, actor):
        if not actor["can_view_summary"]:
            raise PermissionError("Không có quyền xem quân số trong ngày.")
        branch_actor = dict(actor, unit_id=actor["branch_id"])
        result = self.summary(branch_actor, local_today(), "day")
        result["absences"] = [row for row in result["absences"] if row["day"] == local_today()]
        return result


@pytest.fixture
def ui():
    store = FixtureStore()
    settings = auth.AuthSettings("https://idp.example", "baoqs", "client-secret", "https://app.example/auth/callback", "s" * 64)
    client = TestClient(create_app(store, settings), base_url="https://app.example")
    return client, store, settings


def sign_in(client, settings):
    payload = auth._b64(json.dumps({"iss": settings.authority, "sub": "fixture", "exp": int(time.time()) + 600}).encode())
    client.cookies.set("baoqs_session", payload + "." + auth._sign(payload, settings.session_secret))
    client.cookies.set("baoqs_csrf", "fixture-csrf")


def form():
    return dict(csrf_token="fixture-csrf", unit_id="67", day=local_today().isoformat(), expected_revision="0", status_11="sick")


def test_public_and_unauthorized_routes(ui):
    client, store, settings = ui
    assert client.get("/healthz").json() == {"status": "ok", "sso_ready": True}
    assert "Đăng nhập SSO" in client.get("/login").text
    for path in ("/", "/report", "/summary"):
        response = client.get(path, follow_redirects=False)
        assert response.status_code == 303
        assert response.headers["location"] == ("/auth/login?next=/summary" if path == "/summary" else "/login")
    assert client.post("/report", data=form(), follow_redirects=False).status_code == 303
    assert not store.saved


def test_pages_autoescape_and_permissions(ui):
    client, store, settings = ui
    sign_in(client, settings)
    response = client.get("/report")
    assert response.status_code == 200
    assert "&lt;script&gt;" in response.text and "Cán bộ mẫu <script>" not in response.text
    assert 'name="csrf_token" value="fixture-csrf"' in response.text
    assert 'name="status_11"' in response.text
    assert "Ban Giám đốc" in response.text
    assert response.headers["cache-control"] == "no-store"
    assert "frame-ancestors 'none'" in response.headers["content-security-policy"]
    assert client.get("/report?unit_id=23").status_code == 403
    store.actor["can_view_all"] = False
    store.actor["can_view_summary"] = False
    assert client.get("/summary").status_code == 403


def test_save_requires_csrf_and_valid_revision(ui):
    client, store, settings = ui
    sign_in(client, settings)
    data = form()
    data["csrf_token"] = "wrong"
    assert client.post("/report", data=data).status_code == 403
    assert not store.saved
    response = client.post("/report", data=form(), follow_redirects=False)
    assert response.status_code == 303 and "saved=1" in response.headers["location"]
    assert store.saved == [[{"user_id": 11, "status": "sick"}]]
    store.conflict = True
    response = client.post("/report", data=form())
    assert response.status_code == 409 and "người khác" in response.text


def test_duplicate_and_forged_roster_fields(ui):
    client, store, settings = ui
    sign_in(client, settings)
    fields = list(form().items()) + [("unit_id", "368")]
    assert client.post("/report", content=urlencode(fields), headers={"content-type": "application/x-www-form-urlencoded"}).status_code == 400
    data = form()
    data["status_999"] = "present"
    assert client.post("/report", data=data).status_code == 409
    assert not store.saved


def test_summary_week_filter_and_counts(ui):
    client, store, settings = ui
    sign_in(client, settings)
    response = client.get("/summary?period=week&unit_id=67&person=fixture")
    assert response.status_code == 200
    assert "Ngày-người ốm" in response.text and "Thống kê từng cán bộ" in response.text
    data = store.summary(store.actor, local_today(), "week", "67")
    result = summary_context(data)
    assert len(result["days"]) == 7
    assert len(result["days"][0]["rows"]) == 1
    assert result["unit_stats"][0]["sick_people"] == 1
    assert result["unit_stats"][0]["sick_days"] == 2
    assert result["person_stats"][0]["absent"] == 2
    assert result["reported_count"] == 0
    assert client.get("/summary?day=2026-02-30").status_code == 400
    assert client.get("/summary?period=unknown").status_code == 400


def test_summary_context_exposes_roster_size(ui):
    client, store, settings = ui
    store.actor.update(unit_id=259, branch_id=259, can_view_all=False, can_view_summary=True)
    data = store.summary(store.actor, local_today(), "day")
    result = summary_context(data)
    rows = {row["unit_id"]: row for row in result["days"][0]["rows"]}
    assert rows[430]["roster_size"] == 3 and rows[431]["roster_size"] == 2


def test_summary_day_form_for_institute_member(ui):
    client, store, settings = ui
    sign_in(client, settings)
    store.actor.update(unit_id=259, branch_id=259, can_view_all=False, can_view_summary=True, report_unit_ids=[259])
    response = client.get("/summary")  # period=day is the default
    assert response.status_code == 200
    for marker in ("Quản số", "Lý do vắng mặt", "Người báo", "Quản số vắng chi tiết", "Chưa báo", "Cán bộ mẫu"):
        assert marker in response.text
    assert "Tổng hợp đầu mối ngày" not in response.text
    assert "Phòng A trực thuộc Viện CNTT" in response.text
    assert "Mã đơn vị" not in response.text  # unit codes are not shown under unit names


def test_summary_day_form_whole_institute_unchanged(ui):
    client, store, settings = ui
    sign_in(client, settings)
    response = client.get("/summary")  # default fixture actor has can_view_all=True
    assert response.status_code == 200
    assert "Tổng hợp đầu mối ngày" in response.text
    assert "Lý do vắng mặt" not in response.text
    assert "Quản số vắng chi tiết" not in response.text
    assert ">Người báo<" not in response.text


def test_summary_day_form_reporter_and_unreported(ui):
    client, store, settings = ui
    sign_in(client, settings)
    store.actor.update(unit_id=259, branch_id=259, can_view_all=False, can_view_summary=True, report_unit_ids=[259])
    store.report_rows = [dict(unit_id=432, day=local_today(), unit_name="Phòng B trực thuộc Viện CNTT",
                              reporter_name="Trần Văn Báo", total=4, present=3, absent=1,
                              waiting=0, maternity=0, leave=0, sick=1, duty=0)]
    response = client.get("/summary")
    assert "Trần Văn Báo" in response.text
    assert "Chưa báo" in response.text  # rooms 430/431 did not report


def test_today_form_for_institute_member(ui):
    client, store, settings = ui
    sign_in(client, settings)
    store.actor.update(unit_id=430, branch_id=259, can_view_all=False, can_view_summary=True, report_unit_ids=[430])
    response = client.get("/today")
    assert response.status_code == 200
    for marker in ("Quân số trong ngày", "Quản số", "Lý do vắng mặt", "Người báo",
                   "Quản số vắng chi tiết", "Chưa báo", "Cán bộ mẫu"):
        assert marker in response.text
    assert "Cán bộ vắng hôm nay" not in response.text


def test_unconfigured_sso_still_boots(monkeypatch):
    def missing_configuration():
        raise RuntimeError("SSO configuration missing")
    monkeypatch.setattr(auth.AuthSettings, "from_env", missing_configuration)
    app = create_app(FixtureStore())
    client = TestClient(app, base_url="https://app.example")
    assert app.state.sso_ready is False
    assert client.get("/summary", follow_redirects=False).headers["location"] == "/login"
    assert client.get("/healthz").status_code == 200
    assert client.get("/healthz").json()["sso_ready"] is False
    assert "SSO chưa được cấu hình" in client.get("/").text
    assert client.get("/auth/login").status_code == 503
    assert client.get("/preview").status_code == 404


def test_logout_form_returns_to_login(ui):
    client, store, settings = ui
    sign_in(client, settings)
    response = client.post("/auth/logout", data={"csrf_token": "wrong"}, follow_redirects=False)
    assert response.status_code == 403
    response = client.post("/auth/logout", data={"csrf_token": "fixture-csrf"}, follow_redirects=False)
    assert response.status_code == 303
    assert response.headers["location"] == "/login"


def test_parent_and_nested_rooms_have_exact_subtree_scope(ui):
    client, store, settings = ui
    sign_in(client, settings)
    store.actor.update(unit_id=259, branch_id=259, can_view_all=False, can_view_summary=True, report_unit_ids=[259])
    response = client.get("/summary")
    assert response.status_code == 200
    for name in ("Phòng A trực thuộc Viện CNTT", "Ban A1 trực thuộc Phòng A", "Phòng B trực thuộc Viện CNTT"):
        assert name in response.text
    assert "Đơn vị ngoài phạm vi" not in response.text
    assert "Tổng hợp toàn viện" not in response.text and ">Toàn viện<" not in response.text
    assert "Tổng hợp đơn vị" in response.text
    response = client.get("/summary?unit_id=430")
    assert "Mã đơn vị" not in response.text
    # The selector retains the authorized subtree, while the result rows obey the
    # filter: in-scope unit names appear in both the selector and a result row,
    # while unit 432 only appears in the selector.
    assert response.text.count("Phòng A trực thuộc Viện CNTT") >= 2
    assert response.text.count("Ban A1 trực thuộc Phòng A") >= 2
    assert response.text.count("Phòng B trực thuộc Viện CNTT") == 1
    assert client.get("/summary?unit_id=23").status_code == 403
    store.actor.update(unit_id=430, report_unit_ids=[430])
    response = client.get("/summary")
    assert response.status_code == 200
    assert "Phòng B trực thuộc Viện CNTT" not in response.text
    assert response.text.count("Ban A1 trực thuộc Phòng A") >= 2  # selector + result row
    assert client.get("/summary?unit_id=259").status_code == 403
    report = client.get("/report")
    assert report.status_code == 200 and 'name="unit_id" value="430"' in report.text
    assert "Phòng A trực thuộc Viện CNTT" in report.text
    assert client.get("/report?unit_id=259").status_code == 403
    store.actor.update(unit_id=431, report_unit_ids=[431])
    assert client.get("/summary?unit_id=430").status_code == 403
    assert client.get("/summary").status_code == 200


def test_group_only_parent_is_not_missing_and_old_reports_stay_counted(ui):
    client, store, settings = ui
    day = local_today()
    units = [unit.copy() for unit in store.fixture_units() if unit["branch_id"] == 259]
    next(unit for unit in units if unit["id"] == 432)["requires_report"] = False
    counts = dict(present=2, absent=1, waiting=0, maternity=0, leave=0, sick=1, duty=0, total=3)
    data = dict(start=day, end=day, units=units,
                groups=[dict(id=259, name="Viện Công nghệ thông tin", unit_ids=[259,430,431,432])],
                reports=[dict(counts, unit_id=430, day=day, unit_name="Phòng A trực thuộc Viện CNTT"),
                         dict(counts, unit_id=432, day=day, unit_name="Tên đơn vị lịch sử")], absences=[])
    result = summary_context(data)
    assert [row["unit_id"] for row in result["days"][0]["rows"]] == [430,431,432]
    assert result["expected_count"] == 3 and result["reported_count"] == 2
    assert result["days"][0]["groups"][0]["totals"]["total"] == 6
    assert result["days"][0]["totals"]["total"] == 6
    assert result["days"][0]["rows"][-1]["unit_name"] == "Tên đơn vị lịch sử"
    assert len(result["unit_stats"]) == 3


def test_signed_in_home_redirects_to_today(ui):
    client, store, settings = ui
    sign_in(client, settings)
    response = client.get("/", follow_redirects=False)
    assert response.status_code == 303
    assert response.headers["location"] == "/today"


def test_admin_root_has_holiday_home_without_attendance_privileges(ui):
    client, store, settings = ui
    sign_in(client, settings)
    store.actor.update(unit_id=255, branch_id=None, can_view_all=False, can_view_summary=False,
                       can_manage_holidays=True, report_unit_ids=[])
    response = client.get("/", follow_redirects=False)
    assert response.status_code == 303 and response.headers["location"] == "/legacy/holiday"
    assert client.get("/summary").status_code == 403
    assert client.get("/report").status_code == 403


def test_today_overview_is_authenticated_fixed_date_and_read_only(ui):
    client, store, settings = ui
    assert client.get("/today", follow_redirects=False).headers["location"] == "/login"
    assert client.get("/QuanSoTrongNgay/Index", follow_redirects=False).status_code == 303
    sign_in(client, settings)
    for path in ("/today", "/QuanSoTrongNgay/Index"):
        response = client.get(path)
        assert response.status_code == 200
        assert "Quân số trong ngày" in response.text
        assert local_today().strftime("%d/%m/%Y") in response.text
        assert "Cán bộ vắng hôm nay" in response.text and "Lý do vắng" in response.text
        assert 'name="day"' not in response.text and 'name="unit_id"' not in response.text
        assert 'href="/summary' not in response.text.split('<main', 1)[1]
        assert client.get(path + "?day=2020-01-01").status_code == 400
        assert client.get(path + "?unit_id=23").status_code == 400
        assert client.get(path + "?period=week").status_code == 400
        assert client.post(path, data=form()).status_code == 405
    assert not store.saved


def test_today_branch_visibility_does_not_widen_summary_or_write(ui):
    client, store, settings = ui
    sign_in(client, settings)
    store.actor.update(unit_id=430, branch_id=259, can_view_all=False, can_view_summary=True, report_unit_ids=[430])
    response = client.get("/today")
    assert response.status_code == 200
    assert "Phòng A trực thuộc Viện CNTT" in response.text
    assert "Phòng B trực thuộc Viện CNTT" in response.text
    assert "Đơn vị ngoài phạm vi" not in response.text
    assert client.get("/summary?unit_id=432").status_code == 403
    assert client.get("/report?unit_id=432").status_code == 403
    store.actor.update(unit_id=255, branch_id=None, can_view_summary=False, can_view_all=False, report_unit_ids=[])
    assert client.get("/today").status_code == 403


@pytest.fixture
def oidc_flow(ui, monkeypatch):
    client, store, settings = ui
    exchanges = []

    def authorize(self, state, nonce, verifier, prompt=""):
        return settings.authority + "/authorize?" + urlencode({"state": state})

    def exchange(self, code, verifier, nonce):
        exchanges.append((code, verifier, nonce))
        return auth.Principal("fixture", store.actor["username"], "Fixture", "67", {})

    monkeypatch.setattr(auth.OIDCClient, "authorize_url", authorize)
    monkeypatch.setattr(auth.OIDCClient, "callback", exchange)
    return client, store, exchanges


@pytest.mark.parametrize("entry", ["/auth/login", "/api/auth/sso/login"])
def test_oidc_summary_destination_and_permission(oidc_flow, entry):
    client, store, exchanges = oidc_flow
    started = client.get(entry, params={"next": "/summary"}, follow_redirects=False)
    assert started.status_code == 307
    state = client.cookies.get("baoqs_flow")
    response = client.get("/api/auth/sso/callback", params={"state": state, "code": "synthetic-code"},
                          follow_redirects=False)
    assert response.status_code == 307
    assert response.headers["location"] == "/summary"
    assert len(exchanges) == 1
    assert client.cookies.get("baoqs_session")
    assert not client.cookies.get("baoqs_flow")
    assert client.get("/summary").status_code == 200
    store.actor["can_view_summary"] = False
    assert client.get("/summary").status_code == 403
    # Reusing a consumed state cannot exchange another code or create a session.
    replay = client.get("/auth/callback", params={"state": state, "code": "replayed"},
                        follow_redirects=False)
    assert replay.status_code == 400
    assert len(exchanges) == 1


@pytest.mark.parametrize("destination", ["", "https://external.example", "//external.example", "/summary/../login",
                                         "/summary?next=https://external.example"])
def test_oidc_destination_allowlist(oidc_flow, destination):
    client, store, exchanges = oidc_flow
    started = client.get("/auth/login", params={"next": destination}, follow_redirects=False)
    assert started.status_code == 400
    assert not exchanges
    assert not client.cookies.get("baoqs_flow")


def test_oidc_default_landing_and_callback_cannot_override(oidc_flow):
    client, store, exchanges = oidc_flow
    assert client.get("/auth/login", follow_redirects=False).status_code == 307
    state = client.cookies.get("baoqs_flow")
    response = client.get("/auth/callback", params={"state": state, "code": "synthetic-code",
                                                   "next": "https://external.example"},
                          follow_redirects=False)
    assert response.status_code == 307
    assert response.headers["location"] == "/"
    assert len(exchanges) == 1


def test_oidc_callback_requires_code_before_exchange(oidc_flow):
    client, store, exchanges = oidc_flow
    client.get("/auth/login", params={"next": "/summary"}, follow_redirects=False)
    state = client.cookies.get("baoqs_flow")
    response = client.get("/auth/callback", params={"state": state}, follow_redirects=False)
    assert response.status_code == 400
    assert not exchanges
    assert not client.cookies.get("baoqs_session")


def test_oidc_session_reloads_local_identity(oidc_flow):
    client, backend, exchanges = oidc_flow
    client.get("/auth/login", params={"next": "/summary"}, follow_redirects=False)
    state = client.cookies.get("baoqs_flow")
    response = client.get("/auth/callback", params={"state": state, "code": "synthetic-code"},
                          follow_redirects=False)
    assert response.status_code == 307
    identity = json.loads(auth._unb64(client.cookies.get("baoqs_session").split(".")[0]))
    assert identity["id"] == backend.actor["id"]
    assert identity["username"] == backend.actor["username"]
    assert client.get("/summary").status_code == 200
    backend.actor["username"] = "renamed-account"
    assert client.get("/summary", follow_redirects=False).headers["location"] == "/auth/login?next=/summary"


@pytest.mark.parametrize("query,first,last,days", [
    ("period=day&day=2026-02-04", "04/02/2026", "04/02/2026", 1),
    ("period=week&day=2026-02-04", "02/02/2026", "08/02/2026", 7),
    ("period=month&month=2024-02", "01/02/2024", "29/02/2024", 29),
    ("period=range&start=2026-01-30&end=2026-02-02", "30/01/2026", "02/02/2026", 4),
])
def test_summary_period_ranges_forwarded_and_rendered(ui, query, first, last, days):
    client, backend, settings = ui
    sign_in(client, settings)
    response = client.get("/summary?" + query + "&unit_id=67")
    assert response.status_code == 200
    assert first in response.text and last in response.text
    assert response.text.count('class="summary-day"') == days
    assert 'value="month"' in response.text and 'value="range"' in response.text


def test_new_reason_set_offered_and_shown(ui):
    client, store, settings = ui
    sign_in(client, settings)
    # The report form offers exactly the new reasons (plus present); the old ones are gone.
    report = client.get("/report")
    assert report.status_code == 200
    for label in ("Nghỉ chờ", "Nghỉ thai sản", "Nghỉ phép", "Ốm", "Công tác", "Đi học"):
        assert label in report.text
    assert "Không lý do" not in report.text
    # The in-day table for a unit member shows the new reason columns.
    store.actor.update(unit_id=259, branch_id=259, can_view_all=False, can_view_summary=True, report_unit_ids=[259])
    response = client.get("/today")
    assert response.status_code == 200
    for label in ("Nghỉ chờ", "Thai sản", "Phép", "Ốm", "Công tác", "Đi học"):
        assert label in response.text
    assert "Không lý do" not in response.text


def test_historical_reasons_stay_truthful_in_details(ui, monkeypatch):
    client, store, settings = ui
    sign_in(client, settings)
    store.actor.update(unit_id=259, branch_id=259, can_view_all=False, can_view_summary=True, report_unit_ids=[259])
    real_summary = store.summary

    def summary(*args, **kwargs):
        data = real_summary(*args, **kwargs)
        # Unit 430 requires a report, so it always has a row in the in-day grid.
        data["absences"] = [dict(unit_id=430, unit_name="Phòng A trực thuộc Viện CNTT", day=data["start"],
                                 user_id=11, name="Cán bộ mẫu", username="fixture", status="unexplained"),
                            dict(unit_id=430, unit_name="Phòng A trực thuộc Viện CNTT", day=data["start"],
                                 user_id=12, name="Cán bộ đi học", username="fixture2", status="study")]
        return data

    monkeypatch.setattr(store, "summary", summary)
    response = client.get("/summary")
    assert response.status_code == 200
    # The legacy reason shows up truthfully in the "Lý do lịch sử" column;
    # "Đi học" is a regular reason column again.
    assert "Lý do lịch sử" in response.text
    assert "Cán bộ mẫu (Không lý do)" in response.text
    assert "Cán bộ đi học" in response.text


@pytest.mark.parametrize("query", [
    "period=month&month=2026-13",
    "period=month&month=invalid",
    "period=range",
    "period=range&start=2026-02-01",
    "period=range&start=2026-02-02&end=2026-02-01",
    "period=range&start=2026-02-30&end=2026-03-01",
])
def test_summary_invalid_period_inputs_rejected(ui, query):
    client, backend, settings = ui
    sign_in(client, settings)
    assert client.get("/summary?" + query).status_code == 400


def test_report_form_has_location_and_date_range_and_validation(ui, monkeypatch):
    client, store, settings = ui
    sign_in(client, settings)
    today = local_today()
    recorded = []

    def save_with_details(actor, unit_id, entries, day=None, expected_revision=None):
        recorded.append(entries)

    monkeypatch.setattr(store, "save_report", save_with_details)
    page = client.get("/report")
    assert page.status_code == 200
    for marker in ("Địa điểm", "Thời gian", 'name="location_11"', 'name="absent_from_11"', 'name="absent_to_11"'):
        assert marker in page.text

    # Invalid range (to < from) returns 409 without calling store.save_report.
    bad = form()
    bad.update(location_11="Hà Nội", absent_from_11=today.isoformat(), absent_to_11=(today - timedelta(days=1)).isoformat())
    res_bad = client.post("/report", data=bad, follow_redirects=False)
    assert res_bad.status_code == 409 and "Ngày kết thúc" in res_bad.text
    assert not recorded

    # Blank dates default to today..today and location is preserved.
    good = form()
    good.update(status_11="duty", location_11="  Bệnh viện 108  ", absent_from_11="", absent_to_11="")
    res_good = client.post("/report", data=good, follow_redirects=False)
    assert res_good.status_code == 303
    assert recorded == [[{
        "user_id": 11,
        "status": "duty",
        "location": "Bệnh viện 108",
        "absent_from": today,
        "absent_to": today,
    }]]


def test_today_whole_institute_rolls_up_root_without_tong_suffix(ui, monkeypatch):
    client, store, settings = ui
    sign_in(client, settings)
    day = local_today()
    units = [
        dict(id=255, name="Viện Khoa học và Công nghệ quân sự", parent_id=None, branch_id=255, requires_report=True, roster_size=5),
        dict(id=67, name="Phòng Tham mưu", parent_id=255, branch_id=67, requires_report=True, roster_size=2),
        dict(id=430, name="Phòng A trực thuộc Viện CNTT", parent_id=259, branch_id=259, requires_report=True, roster_size=3),
        dict(id=432, name="Phòng B trực thuộc Viện CNTT", parent_id=259, branch_id=259, requires_report=True, roster_size=4),
    ]
    groups = [
        dict(id=255, name="Viện Khoa học và Công nghệ quân sự", unit_ids=[255]),
        dict(id=67, name="Phòng Tham mưu", unit_ids=[67]),
        dict(id=259, name="Viện Công nghệ thông tin", unit_ids=[430, 432]),
    ]
    reports = [dict(unit_id=432, day=day, unit_name="Phòng B trực thuộc Viện CNTT",
                    reporter_name="Trần Văn Báo", total=4, present=3, absent=1,
                    waiting=0, maternity=0, leave=0, sick=1, duty=0, study=0)]
    data = dict(
        start=day, end=day, units=units, groups=groups, reports=reports, unreported=[], absences=[],
    )
    monkeypatch.setattr(store, "daily_overview", lambda actor: data)
    monkeypatch.setattr(store, "summary", lambda *args, **kwargs: data)
    response = client.get("/today")
    assert response.status_code == 200
    assert "(tổng)" not in response.text
    assert "Tổng đã báo" not in response.text
    # Root appears once as the top total-row, summing all branches (5+2+3+4 = 14),
    # and its direct roster row appears immediately below as Trực thuộc Viện KH-CN quân sự.
    assert '<tr class="total-row"><th scope="row">Viện Khoa học và Công nghệ quân sự</th><td>1 / 4 đã báo</td><td class="number">14</td>' in response.text
    assert '<tr class="unit-row"><th scope="row" class="unit-cell">Trực thuộc Viện KH-CN quân sự</th><td><span class="workspace-status is-pending">Chưa báo</span></td><td class="number">5</td>' in response.text
    # Single-report co quan appears once without a duplicate summary row, showing roster_size=2.
    assert response.text.count("Phòng Tham mưu") == 1
    assert '<th scope="row" class="unit-cell">Phòng Tham mưu</th><td><span class="workspace-status is-pending">Chưa báo</span></td><td class="number">2</td>' in response.text
    # Multi-room institute shows its combined headcount (3+4 = 7) on its branch row.
    assert '<tr class="branch-row"><th scope="row" class="unit-cell">Viện Công nghệ thông tin</th><td>1 / 2 đã báo</td><td class="number">7</td>' in response.text
    summary_res = client.get("/summary")
    assert summary_res.status_code == 200
    assert '<th scope="row" class="group-name">Trực thuộc Viện KH-CN quân sự</th><td>0 / 1</td><td class="number">5</td>' in summary_res.text


def test_reason_column_order_and_carried_absences_on_today(ui, monkeypatch):
    client, store, settings = ui
    sign_in(client, settings)
    day = local_today()
    units = [
        dict(id=255, name="Viện Khoa học và Công nghệ quân sự", parent_id=None, branch_id=255, requires_report=True, roster_size=2),
        dict(id=67, name="Phòng Tham mưu", parent_id=255, branch_id=67, requires_report=True, roster_size=3),
    ]
    groups = [
        dict(id=255, name="Viện Khoa học và Công nghệ quân sự", unit_ids=[255]),
        dict(id=67, name="Phòng Tham mưu", unit_ids=[67]),
    ]
    carried_reports = [dict(
        unit_id=67, day=day, unit_name="Phòng Tham mưu", branch_id=67, carried=True,
        total=0, present=0, absent=1, duty=0, study=0, leave=0, sick=0, waiting=0, maternity=1,
    )]
    absences = [dict(
        unit_id=67, unit_name="Phòng Tham mưu", branch_id=67, day=day, user_id=21,
        name="Nguyễn Thị Mai", username="maint", status="maternity", location="Nhà riêng",
        absent_from=day - timedelta(days=5), absent_to=day + timedelta(days=30), carried=True,
    )]
    monkeypatch.setattr(store, "daily_overview", lambda actor: dict(
        start=day, end=day, units=units, groups=groups, reports=[], carried_reports=carried_reports,
        unreported=[], absences=absences,
    ))
    today_res = client.get("/today")
    assert today_res.status_code == 200
    expected_headers = (
        '<th scope="col" class="number">Công tác</th>'
        '<th scope="col" class="number">Đi học</th>'
        '<th scope="col" class="number">Phép</th>'
        '<th scope="col" class="number">Ốm</th>'
        '<th scope="col" class="number">Nghỉ chờ</th>'
        '<th scope="col" class="number">Thai sản</th>'
    )
    assert expected_headers in today_res.text
    # Unreported unit 67 still shows 1 absent and 1 maternity from ongoing period.
    assert '<th scope="row" class="unit-cell">Phòng Tham mưu</th><td><span class="workspace-status is-pending">Chưa báo</span></td><td class="number">3</td><td class="number">—</td><td class="number">1</td><td class="number">0</td><td class="number">0</td><td class="number">0</td><td class="number">0</td><td class="number">0</td><td class="number">1</td>' in today_res.text
    assert "Nguyễn Thị Mai" in today_res.text and "Mặc định theo kỳ nghỉ" in today_res.text
    summary_res = client.get("/summary")
    assert summary_res.status_code == 200
    assert expected_headers in summary_res.text
    # Single-unit Phòng Tham mưu appears once in unit_stats (not duplicated in branch_stats).
    assert '<tr class="total-row"><th scope="row">Phòng Tham mưu</th>' not in summary_res.text


def test_unit_view_displays_absence_period_and_no_duplicate_branch_stats(ui, monkeypatch):
    client, store, settings = ui
    sign_in(client, settings)
    store.actor.update(unit_id=259, branch_id=259, can_view_all=False, can_view_summary=True, report_unit_ids=[430])
    day = local_today()
    a_from = day - timedelta(days=2)
    a_to = day + timedelta(days=3)
    expected_period = f"{a_from.strftime('%d/%m/%Y')} – {a_to.strftime('%d/%m/%Y')}"
    units = [
        dict(id=430, name="Phòng A trực thuộc Viện CNTT", parent_id=259, branch_id=259, requires_report=True, roster_size=3),
        dict(id=432, name="Phòng B trực thuộc Viện CNTT", parent_id=259, branch_id=259, requires_report=True, roster_size=4),
    ]
    groups = [dict(id=259, name="Viện Công nghệ thông tin", unit_ids=[430, 432])]
    absences = [dict(
        unit_id=430, unit_name="Phòng A trực thuộc Viện CNTT", branch_id=259, day=day, user_id=21,
        name="Nguyễn Thị Mai", username="maint", status="leave", location="Hà Nội",
        absent_from=a_from, absent_to=a_to, carried=True,
    )]
    monkeypatch.setattr(store, "daily_overview", lambda actor: dict(
        start=day, end=day, units=units, groups=groups, reports=[], carried_reports=[], unreported=[], absences=absences,
    ))
    monkeypatch.setattr(store, "summary", lambda *args, **kwargs: dict(
        start=day, end=day, units=units, groups=groups, reports=[], carried_reports=[], unreported=[], absences=absences,
    ))
    expected_text = f"Nguyễn Thị Mai (Hà Nội, {expected_period}) [mặc định]"
    assert expected_text in client.get("/today").text
    summary_text = client.get("/summary").text
    assert expected_text in summary_text
    # Multi-unit institute still has branch_stats total row in Ốm, nghỉ theo đơn vị.
    assert '<tr class="total-row"><th scope="row">Viện Công nghệ thông tin</th>' in summary_text



