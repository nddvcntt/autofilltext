"""Standalone backtest for the new absence-reason set (no pytest).

Runs inside the baoqs-web image against a temporary PostgreSQL container.
Env:
  BAOQS_TEST_DATABASE_URL  admin DSN for the temporary postgres (database "postgres")
  BAOQS_SRC                path of the staging source tree (package "staging")
"""
import json
import os
import sys
import time
import uuid
from datetime import timedelta
from pathlib import Path

import psycopg
from psycopg import sql
from psycopg.conninfo import make_conninfo

SRC = Path(os.environ["BAOQS_SRC"])
ADMIN_DSN = os.environ["BAOQS_TEST_DATABASE_URL"]
sys.path.insert(0, str(SRC))

from staging import auth, store  # noqa: E402
from staging.app import create_app, local_today  # noqa: E402
from staging.store import _summary_bounds  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402

FAILURES = []


def check(name, cond, detail=""):
    print(("[PASS] " if cond else "[FAIL] ") + name + ("" if cond else "  -> " + str(detail)))
    if not cond:
        FAILURES.append(name)


# --------------------------------------------------------------------------
# Part 1: store + real PostgreSQL (same fixtures as tests/test_store.py)
# --------------------------------------------------------------------------
ROOT = 255
ALL_UNITS = {255, 23, 67, 371, 368, 380, 278, 382, 259, 999, 998, 24, 444}


def setup_database():
    name = "baoqs_reasons_test_" + uuid.uuid4().hex[:12]
    role = name + "_app"
    with psycopg.connect(ADMIN_DSN, autocommit=True) as admin:
        admin.execute(sql.SQL("CREATE DATABASE {}").format(sql.Identifier(name)))
        app_dsn = make_conninfo(ADMIN_DSN, dbname=name)
        admin.execute(sql.SQL("CREATE ROLE {} NOLOGIN").format(sql.Identifier(role)))
        with psycopg.connect(app_dsn) as conn:
            conn.execute(
                """CREATE TABLE public.units(id integer PRIMARY KEY, code varchar(64) UNIQUE NOT NULL,
                    name varchar(255) NOT NULL,parent_id integer REFERENCES public.units(id),
                    is_active boolean NOT NULL DEFAULT true,sort_order integer NOT NULL DEFAULT 50);
                    CREATE TABLE public.users(id integer PRIMARY KEY,username varchar(128) UNIQUE NOT NULL,
                    full_name varchar(255) NOT NULL,unit_id integer REFERENCES public.units(id),
                    role varchar(32) NOT NULL DEFAULT 'member',sso_sub varchar(64),
                    is_active boolean NOT NULL DEFAULT true,password_hash varchar(128));"""
            )
            for unit, parent, uname in [(255, None, "Viện"), (23, 255, "Unit 23"), (67, 255, "Tham mưu"),
                                        (371, 67, "Unit 371"), (368, 255, "BGD"),
                                        (380, 255, "Unit 380"), (278, 380, "Unit 278"), (382, 255, "Unit 382"),
                                        (259, 255, "Unit 259"), (999, 380, "Child"), (998, 380, "Sibling"),
                                        (24, 255, "Viện Tên lửa cũ"), (444, 382, "Unit 444")]:
                conn.execute("INSERT INTO public.units(id,code,name,parent_id)VALUES(%s,%s,%s,%s)",
                             (unit, str(unit), uname, parent))
            # Production deactivates the legacy duplicate units; mirror it (24 and 259).
            conn.execute("UPDATE public.units SET is_active=false WHERE id IN (24, 259)")
            for row in [(1, "reporter", "Reporter", 999, "member"), (2, "person", "Original name", 999, "member"),
                        (3, "staff", "Staff", 67, "member"), (4, "planner", "Planner", 67, "member"),
                        (5, "leader", "Leader", 371, "unit_leader"), (6, "director", "Director", 368, "member"),
                        (7, "parent", "Parent", 259, "member"), (8, "sibling", "Sibling", 998, "member"),
                        (9, "admin", "Admin", 255, "admin"), (10, "super", "Super", 380, "member"),
                        (11, "legacy", "Legacy", 24, "member"), (13, "nested", "Nested", 444, "member")]:
                conn.execute("INSERT INTO public.users(id,username,full_name,unit_id,role)VALUES(%s,%s,%s,%s,%s)", row)
            pkg = SRC / "staging"
            conn.execute((pkg / "db.sql").read_text(encoding="utf-8-sig"))
            grants = (pkg / "grants.sql").read_text().replace(':"app_role"', sql.Identifier(role).as_string(conn))
            conn.execute(grants)
        return app_dsn, role, name


def part1_store(app_dsn, role):
    # Edit window: same as the pytest autouse fixture (07:30, before the 08:00 cutoff).
    store.now_vn = lambda: store.datetime(2026, 11, 27, 7, 30, tzinfo=store.ZoneInfo("Asia/Ho_Chi_Minh"))
    store._connect = lambda: psycopg.connect(app_dsn, row_factory=psycopg.rows.dict_row, options="-c role=" + role)
    os.environ["DATABASE_URL"] = app_dsn

    normal = store.bind_identity("https://sso.example", "subject-reporter", "reporter", 999)
    saved = store.save_report(normal, 999, [dict(user_id=1, status="waiting"), dict(user_id=2, status="maternity")],
                              expected_revision=0)
    check("store: lưu báo cáo nghỉ chờ/thai sản", saved["report"]["revision"] == 1, saved)
    try:
        store.save_report(normal, 999, [dict(user_id=1, status="unexplained"), dict(user_id=2, status="present")],
                          expected_revision=1)
        check("store: từ chối mã lý do lịch sử 'unexplained'", False, "không có ngoại lệ")
    except ValueError:
        check("store: từ chối mã lý do lịch sử 'unexplained'", True)
    saved_study = store.save_report(normal, 999, [dict(user_id=1, status="study"), dict(user_id=2, status="present")],
                                    expected_revision=1)
    check("store: lưu báo cáo đi học", saved_study["report"]["revision"] == 2, saved_study)
    report = store.get_report(normal, 999)
    statuses = {r["user_id"]: r["status"] for r in report["roster"]}
    check("store: danh sách hiện đúng trạng thái mới", statuses == {1: "study", 2: "present"}, statuses)
    history = report["history"][0]
    check("store: lịch sử có cột study",
          history["study"] == 1 and history["present"] == 1 and history["absent"] == 1, history)
    row = next(r for r in store.summary(normal)["reports"] if r["unit_id"] == 999)
    check("store: tổng hợp ngày có cột mới",
          row["study"] == 1 and row["absent"] == 1, row)

    # Historical entries keep their true status and still count as absent.
    with psycopg.connect(app_dsn) as conn:
        yesterday = store.today() - timedelta(days=1)
        conn.execute("INSERT INTO baoqs.reports(unit_id,day,unit_name,reporter_id,reporter_name) "
                     "VALUES(999,%s,'Child',1,'Reporter')", (yesterday,))
        conn.execute("INSERT INTO baoqs.entries(unit_id,day,user_id,name,username,status) "
                     "VALUES(999,%s,2,'Original name','person','study')", (yesterday,))
    historic = store.summary(normal, day=yesterday)
    hrow = next(r for r in historic["reports"] if r["unit_id"] == 999)
    check("store: bản ghi lịch sử 'study' vẫn tính vào tổng vắng",
          hrow["absent"] == 1 and hrow["waiting"] == 0 and hrow["maternity"] == 0, hrow)
    check("store: chi tiết vắng giữ nguyên lý do lịch sử",
          historic["absences"] and historic["absences"][0]["status"] == "study", historic["absences"])

    # Location, default today..today dates, validation, and multi-day carry-over.
    try:
        store.save_report(normal, 999, [
            dict(user_id=1, status="duty", location="Hà Nội", absent_from=store.today(), absent_to=store.today() - timedelta(days=1)),
            dict(user_id=2, status="present"),
        ], expected_revision=2)
        check("store: từ chối khoảng thời gian kết thúc trước bắt đầu", False, "không có ngoại lệ")
    except ValueError:
        check("store: từ chối khoảng thời gian kết thúc trước bắt đầu", True)

    day_now = store.today()
    store.save_report(normal, 999, [
        dict(user_id=1, status="duty", location="Đà Nẵng", absent_from=day_now, absent_to=day_now + timedelta(days=2)),
        dict(user_id=2, status="sick"),
    ], expected_revision=2)
    next_day = day_now + timedelta(days=1)
    store.now_vn = lambda: store.datetime(next_day.year, next_day.month, next_day.day, 7, 30, tzinfo=store.ZoneInfo("Asia/Ho_Chi_Minh"))
    carried_report = store.get_report(normal, 999)
    cr = {r["user_id"]: r for r in carried_report["roster"]}
    check("store: tự động điền vắng nhiều ngày sang hôm sau",
          carried_report["carried_count"] == 1 and cr[1]["status"] == "duty" and cr[1]["location"] == "Đà Nẵng" and cr[1]["carried"] is True and cr[2]["status"] == "present",
          carried_report)
    ov_carried = store.daily_overview(normal)
    check("store: daily_overview hiện người vắng nhiều ngày khi đơn vị chưa báo",
          any(r["unit_id"] == 999 and r["absent"] == 1 and r["duty"] == 1 for r in ov_carried["carried_reports"])
          and any(a["user_id"] == 1 and a["carried"] and a["location"] == "Đà Nẵng" for a in ov_carried["absences"]),
          ov_carried)
    store.save_report(normal, 999, [dict(user_id=1, status="present"), dict(user_id=2, status="present")], expected_revision=0)
    day_after = day_now + timedelta(days=2)
    store.now_vn = lambda: store.datetime(day_after.year, day_after.month, day_after.day, 7, 30, tzinfo=store.ZoneInfo("Asia/Ho_Chi_Minh"))
    overridden = store.get_report(normal, 999)
    check("store: sửa về có mặt thì buổi sau không tự động điền nữa",
          overridden["carried_count"] == 0 and all(r["status"] == "present" for r in overridden["roster"]),
          overridden)

    # Direct-institute functional account duplicating a sub-unit member is excluded,
    # whereas a personal member account with the same name is preserved.
    with psycopg.connect(app_dsn) as conn:
        conn.execute("INSERT INTO public.users(id,username,full_name,unit_id,role) VALUES(99,'dup_admin','Nested',382,'admin')")
        conn.execute("INSERT INTO public.users(id,username,full_name,unit_id,role) VALUES(100,'nested_personal','Nested',382,'member')")
    with store._connect() as conn:
        units, mapping = store._directory(conn)
        counts = store._direct_counts(conn, units, mapping)
        roster_382 = store._roster(conn, 382, units, mapping)
    check("store: loại tài khoản chức năng trực tiếp viện trùng tên, giữ tài khoản cá nhân",
          counts.get(382, 0) == 1 and [r["user_id"] for r in roster_382] == [11, 100],
          dict(counts=counts, roster_382=roster_382))


# --------------------------------------------------------------------------
# Part 2: UI routes with a synthetic store (same as tests/test_ui.py)
# --------------------------------------------------------------------------
class FixtureStore:
    def __init__(self):
        self.actor = dict(id=1, username="fixture_planner", full_name="Cán bộ mẫu <script>",
                          unit_id=67, branch_id=67, can_view_all=True, can_view_summary=True,
                          can_manage_holidays=False, report_unit_ids=[67, 368])
        self.saved = []
        self.report_rows = [dict(unit_id=432, day=local_today(), unit_name="Phòng B trực thuộc Viện CNTT",
                                 reporter_name="Trần Văn Báo", total=4, present=3, absent=1,
                                 waiting=0, maternity=0, leave=0, sick=1, duty=0)]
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


def sign_in(client, settings):
    payload = auth._b64(json.dumps({"iss": settings.authority, "sub": "fixture",
                                   "exp": int(time.time()) + 600}).encode())
    client.cookies.set("baoqs_session", payload + "." + auth._sign(payload, settings.session_secret))
    client.cookies.set("baoqs_csrf", "fixture-csrf")


def part2_ui():
    fake = FixtureStore()
    settings = auth.AuthSettings("https://idp.example", "baoqs", "client-secret",
                                 "https://app.example/auth/callback", "s" * 64)
    client = TestClient(create_app(fake, settings), base_url="https://app.example")
    check("ui: /healthz", client.get("/healthz").json()["status"] == "ok")
    sign_in(client, settings)

    report = client.get("/report")
    check("ui: trang báo cáo 200", report.status_code == 200, report.status_code)
    for label in ("Nghỉ chờ", "Nghỉ thai sản", "Nghỉ phép", "Ốm", "Công tác", "Đi học"):
        check("ui: form báo cáo có lý do mới '" + label + "'", label in report.text)
    check("ui: form báo cáo không còn 'Không lý do'", "Không lý do" not in report.text)
    check("ui: form báo cáo không hiển thị mã đơn vị", "Mã đơn vị" not in report.text)
    check("ui: form báo cáo có trường địa điểm và thời gian", "Địa điểm" in report.text and "Thời gian" in report.text and 'name="absent_from_11"' in report.text)

    # In-day table for a unit member shows the new reason columns.
    fake.actor.update(unit_id=259, branch_id=259, can_view_all=False, can_view_summary=True, report_unit_ids=[259])
    today = client.get("/today")
    check("ui: /today 200", today.status_code == 200, today.status_code)
    for label in ("Công tác", "Đi học", "Phép", "Ốm", "Nghỉ chờ", "Thai sản"):
        check("ui: /today có cột '" + label + "'", label in today.text)
    check("ui: /today đặt Công tác, Đi học trước Nghỉ chờ, Thai sản",
          today.text.index("Công tác") < today.text.index("Đi học") < today.text.index("Nghỉ chờ") < today.text.index("Thai sản"))
    check("ui: /today không còn cột lý do lịch sử", "Không lý do" not in today.text)
    check("ui: /today không hiển thị mã đơn vị", "Mã đơn vị" not in today.text)

    # Historical legacy reasons stay truthful in the detail grid.
    real_summary = fake.summary

    def summary_with_legacy(*args, **kwargs):
        data = real_summary(*args, **kwargs)
        # Unit 430 requires a report, so it always has a row in the in-day grid.
        data["absences"] = [dict(unit_id=430, unit_name="Phòng A trực thuộc Viện CNTT", day=data["start"],
                                 user_id=11, name="Cán bộ mẫu", username="fixture", status="unexplained"),
                            dict(unit_id=430, unit_name="Phòng A trực thuộc Viện CNTT", day=data["start"],
                                 user_id=12, name="Cán bộ đi học", username="fixture2", status="study")]
        return data

    fake.summary = summary_with_legacy
    summary = client.get("/summary")
    check("ui: /summary 200", summary.status_code == 200, summary.status_code)
    check("ui: /summary hiện cột 'Lý do lịch sử'", "Lý do lịch sử" in summary.text)
    check("ui: /summary hiển thị đúng lý do lịch sử", "Cán bộ mẫu (Không lý do)" in summary.text)
    check("ui: /summary hiển thị 'Đi học' ở cột đi học", "Cán bộ đi học" in summary.text)
    check("ui: /summary có cột lý do mới", "Nghỉ chờ" in summary.text and "Thai sản" in summary.text and "Đi học" in summary.text)
    check("ui: /summary không hiển thị mã đơn vị", "Mã đơn vị" not in summary.text)
    check("ui: /summary không hiển thị 'đơn vị trực tiếp'", "đơn vị trực tiếp" not in summary.text)


def main():
    app_dsn, role, db_name = setup_database()
    try:
        part1_store(app_dsn, role)
        part2_ui()
    finally:
        with psycopg.connect(ADMIN_DSN, autocommit=True) as admin:
            admin.execute(sql.SQL("DROP DATABASE {} WITH (FORCE)").format(sql.Identifier(db_name)))
            admin.execute(sql.SQL("DROP ROLE IF EXISTS {}").format(sql.Identifier(db_name + "_app")))
    print()
    if FAILURES:
        print("RESULT: FAIL — " + str(len(FAILURES)) + " ca lỗi: " + "; ".join(FAILURES))
        sys.exit(1)
    print("RESULT: PASS — mọi ca kiểm tra đạt")


if __name__ == "__main__":
    main()
