"""Vietnamese attendance UI for the institute-wide BaoQS service."""
from __future__ import annotations

import secrets
import re
from collections import defaultdict
from datetime import date, datetime, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import RedirectResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from starlette.concurrency import run_in_threadpool
from starlette.exceptions import HTTPException as StarletteHTTPException

from . import auth
from .store import report_editable

STATUSES = {
    "present": "Có mặt", "duty": "Công tác", "study": "Đi học",
    "leave": "Nghỉ phép", "sick": "Ốm", "waiting": "Nghỉ chờ", "maternity": "Nghỉ thai sản",
}
# Historical statuses kept for display only; they no longer appear in reports.
LEGACY_STATUSES = {"unexplained": "Không lý do"}
STATUS_LABELS = {**STATUSES, **LEGACY_STATUSES}
COUNTS = ("total", "present", "absent", "duty", "study", "leave", "sick", "waiting", "maternity")
ROOT = Path(__file__).parent


def local_today():
    return datetime.now(ZoneInfo("Asia/Ho_Chi_Minh")).date()


def parse_day(value):
    try:
        if value and (not isinstance(value, str) or not re.fullmatch(r"\d{4}-\d{2}-\d{2}", value)):
            raise ValueError
        parsed = date.fromisoformat(value) if value else local_today()
        if value and parsed.isoformat() != value:
            raise ValueError
        if parsed > date.max - timedelta(days=7):
            raise ValueError
        return parsed
    except (ValueError, TypeError):
        raise HTTPException(400, "Ngày không hợp lệ. Vui lòng chọn lại ngày báo cáo.") from None


def _parse_iso_day(value):
    if not isinstance(value, str) or not re.fullmatch(r"\d{4}-\d{2}-\d{2}", value):
        raise ValueError("Khoảng thời gian vắng không hợp lệ.")
    parsed = date.fromisoformat(value)
    if parsed.isoformat() != value:
        raise ValueError("Khoảng thời gian vắng không hợp lệ.")
    return parsed


def _format_absence_period(row):
    """Format an absence's from/to dates for display."""
    raw_from = row.get("absent_from")
    raw_to = row.get("absent_to")
    if not raw_from and not raw_to:
        return "—"

    def to_date(val):
        if isinstance(val, datetime):
            return val.date()
        if isinstance(val, date):
            return val
        return date.fromisoformat(str(val))

    try:
        start = to_date(raw_from or raw_to)
        end = to_date(raw_to or raw_from)
    except (TypeError, ValueError):
        return "—"
    if start == end:
        return start.strftime("%d/%m/%Y")
    return f"{start.strftime('%d/%m/%Y')} – {end.strftime('%d/%m/%Y')}"


def summary_context(data, person=""):
    """Roll up direct reports once while retaining exact unit and branch membership."""
    units = data["units"]
    indexed = {(str(row["unit_id"]), row["day"]): row for row in data["reports"]}
    carried_indexed = {(str(row["unit_id"]), row["day"]): row for row in data.get("carried_reports", [])}
    branches = data.get("groups") or [dict(id=unit["id"], name=unit["name"], unit_ids=[unit["id"]]) for unit in units]
    start, end = data["start"], data["end"]
    days = []
    cursor = data.get("detail_start", start)
    detail_end = data.get("detail_end", end)
    while cursor <= detail_end:
        rows = []
        for unit in units:
            report = indexed.get((str(unit["id"]), cursor))
            carried = None if report is not None else carried_indexed.get((str(unit["id"]), cursor))
            required = unit.get("requires_report", True)
            if not required and report is None and carried is None:
                continue
            source = report or carried or {}
            rows.append(dict(source, unit_id=unit["id"],
                             unit_name=report.get("unit_name", unit["name"]) if report else unit["name"],
                             branch_id=unit.get("branch_id", unit["id"]), parent_id=unit.get("parent_id"),
                             roster_size=unit.get("roster_size", 0),
                             requires_report=required, reported=report is not None,
                             has_carried=carried is not None, future=cursor > local_today()))
        grouped = []
        for branch in branches:
            identifiers = {str(identifier) for identifier in branch["unit_ids"]}
            members = [row for row in rows if str(row["unit_id"]) in identifiers]
            grouped.append(dict(id=branch["id"], name=branch["name"], rows=members,
                                headcount=sum(row["total"] if row["reported"] else row.get("roster_size", 0) for row in members),
                                totals={key: sum(row.get(key, 0) for row in members) for key in COUNTS},
                                reported=sum(row["reported"] for row in members),
                                expected=len(members) if cursor <= local_today() else 0))
        days.append({"label": cursor.strftime("%d/%m/%Y"), "rows": rows, "groups": grouped,
                     "headcount": sum(row["total"] if row["reported"] else row.get("roster_size", 0) for row in rows),
                     "totals": {key: sum(row.get(key, 0) for row in rows) for key in COUNTS},
                     "reported": sum(row["reported"] for row in rows),
                     "expected": len(rows) if cursor <= local_today() else 0})
        cursor += timedelta(days=1)
    absences = data["absences"]
    if person:
        term = person.casefold()
        absences = [row for row in absences if term in row["name"].casefold() or term in row["username"].casefold()]

    def absence_stats(name, rows):
        sick = [row for row in rows if row["status"] == "sick"]
        leave = [row for row in rows if row["status"] == "leave"]
        return dict(name=name, sick_people=len({row["user_id"] for row in sick}),
                    sick_days=len({(row["user_id"], row["day"]) for row in sick}),
                    leave_people=len({row["user_id"] for row in leave}),
                    leave_days=len({(row["user_id"], row["day"]) for row in leave}))

    unit_stats = []
    for unit in units:
        rows = [row for row in absences if str(row["unit_id"]) == str(unit["id"])]
        has_report = any(str(report["unit_id"]) == str(unit["id"]) for report in data["reports"])
        if unit.get("requires_report", True) or rows or has_report:
            unit_stats.append(dict(absence_stats(unit["name"], rows), unit_id=unit["id"]))
    branch_stats = []
    for branch in branches:
        identifiers = {str(identifier) for identifier in branch["unit_ids"]}
        if len(identifiers) > 1:
            rows = [row for row in absences if str(row["unit_id"]) in identifiers]
            branch_stats.append(absence_stats(branch["name"], rows))
    grouped_people = defaultdict(list)
    for row in absences:
        grouped_people[(row["unit_id"], row["user_id"])].append(row)
    people = []
    for rows in grouped_people.values():
        first = rows[0]
        people.append({"unit_name": first["unit_name"], "unit_id": first["unit_id"],
                       "name": first["name"], "username": first["username"],
                       "sick": len({row["day"] for row in rows if row["status"] == "sick"}),
                       "leave": len({row["day"] for row in rows if row["status"] == "leave"}),
                       "absent": len({row["day"] for row in rows})})
    return {"days": days, "reported_count": data.get("reported_count", sum(day["reported"] for day in days)),
            "expected_count": data.get("expected_count", sum(day["expected"] for day in days)), "unit_stats": unit_stats,
            "branch_stats": branch_stats, "person_stats": people, "absences": absences,
            "date_range": start.strftime("%d/%m/%Y") + (" – " + end.strftime("%d/%m/%Y") if end > start else "")}


def create_app(store=None, settings=None, shared_settings=None, mail_client=None):
    if store is None:
        from . import store as store_module
        store = store_module
    if settings is None:
        try:
            settings = auth.AuthSettings.from_env()
        except RuntimeError:
            settings = None
    app = FastAPI(title="Báo quân số Viện Khoa học", docs_url=None, redoc_url=None)
    app.state.store = store
    app.state.auth_settings = settings
    app.state.sso_ready = settings is not None
    app.state.shared_login = shared_settings is not None
    app.state.ui_context = {}
    templates = Jinja2Templates(directory=str(ROOT / "templates"))
    app.mount("/static", StaticFiles(directory=str(ROOT / "static")), name="static")

    def lookup(principal):
        return store.bind_oidc_username(principal.username)

    if settings is not None:
        router = auth.create_auth_router(settings, lookup)
        app.include_router(router)
        app.add_api_route("/api/auth/sso/login", next(route.endpoint for route in router.routes if route.path == "/auth/login"), methods=["GET"])
        app.add_api_route("/api/auth/sso/callback", next(route.endpoint for route in router.routes if route.path == "/auth/callback"), methods=["GET"])
    else:
        @app.get("/auth/login")
        def unavailable_login():
            raise HTTPException(503, "SSO chưa được cấu hình. Vui lòng liên hệ quản trị viên.")

    @app.middleware("http")
    async def security_headers(request, call_next):
        response = await call_next(request)
        response.headers["Cache-Control"] = "no-store"
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["Referrer-Policy"] = "same-origin"
        response.headers["Content-Security-Policy"] = "default-src 'self'; style-src 'self'; script-src 'self'; img-src 'self'; frame-ancestors 'none'; base-uri 'self'; form-action 'self'"
        return response

    def get_actor(request):
        if shared_settings is not None and request.cookies.get('baoqs_shared_session'):
            identity = auth.read_shared_session(request, shared_settings)
            return store.load_shared_actor(identity['id'], identity['username']) if identity else None
        if settings is None:
            return None
        identity = auth.read_session(request, settings)
        if not identity:
            return None
        if "id" in identity:
            return store.load_shared_actor(identity["id"], identity["username"])
        return store.load_actor(identity["issuer"], identity["subject"])

    def render(request, name, context=None, status=200):
        values = {"request": request, "actor": None, "csrf_token": auth.csrf_token(request),
                  "sso_ready": app.state.sso_ready,
                  "shared_login": app.state.shared_login,
                  "statuses": STATUSES, "status_labels": STATUS_LABELS,
                  "legacy_statuses": tuple(LEGACY_STATUSES),
                  "format_absence_period": _format_absence_period,
                  "title": "Báo quân số"}
        values.update(context or {})
        values.update(app.state.ui_context)
        return templates.TemplateResponse(request=request, name=name, context=values, status_code=status)

    @app.exception_handler(StarletteHTTPException)
    async def http_error(request, error):
        messages = {400: "Dữ liệu chưa hợp lệ", 403: "Không có quyền truy cập", 404: "Không tìm thấy trang", 405: "Thao tác không được hỗ trợ", 503: "Dịch vụ tạm thời chưa sẵn sàng"}
        return render(request, "error.html", {"title": messages.get(error.status_code, "Không thể hoàn tất yêu cầu"),
                                              "message": str(error.detail)}, error.status_code)

    @app.exception_handler(PermissionError)
    async def permission_error(request, error):
        return render(request, "error.html", {"title": "Không có quyền truy cập", "message": str(error)}, 403)

    @app.exception_handler(ValueError)
    async def value_error(request, error):
        return render(request, "error.html", {"title": "Dữ liệu chưa hợp lệ", "message": str(error)}, 400)

    @app.exception_handler(Exception)
    async def unavailable(request, error):
        return render(request, "error.html", {"title": "Dịch vụ tạm thời chưa sẵn sàng",
                                              "message": "Vui lòng thử lại sau hoặc liên hệ quản trị viên."}, 503)

    @app.get("/healthz")
    def health():
        return {"status": "ok", "sso_ready": app.state.sso_ready}

    def login_form(request, error=None, username="", status=200):
        token = auth.csrf_token(request) or secrets.token_urlsafe(32)
        response = render(request, "login.html", {"title": "Đăng nhập", "login_error": error,
                                                  "username": username, "csrf_token": token}, status)
        response.set_cookie("baoqs_csrf", token, secure=True, httponly=True, samesite="lax", max_age=3600)
        return response

    app.state.login_form = login_form

    @app.get("/Account/Login", include_in_schema=False)
    @app.get("/login")
    def login(request: Request):
        return login_form(request)

    if shared_settings is not None:
        upstream = mail_client or auth.MailLoginClient(shared_settings)

        @app.post('/login')
        async def shared_login(request: Request):
            form = await request.form(max_fields=5)
            if not auth.validate_csrf(request, form.get('csrf_token')):
                raise HTTPException(403, 'Phiên đăng nhập đã hết hạn. Vui lòng mở lại trang đăng nhập.')
            if any(len(form.getlist(key)) != 1 for key in form):
                raise HTTPException(400, 'Biểu mẫu đăng nhập không hợp lệ.')
            username = str(form.get('username', '')).strip()
            password = str(form.get('password', ''))
            if not username or len(username) > 128 or not password or len(password) > 4096:
                return login_form(request, 'Tên đăng nhập hoặc mật khẩu chưa đúng.', username[:128], 401)
            try:
                profile = await run_in_threadpool(upstream.login, username, password)
                actor = await run_in_threadpool(store.bind_shared_profile, profile['username'], profile['unit_id'], profile['id'])
            except auth.SharedLoginError as error:
                return login_form(request, str(error), username, error.status_code)
            except PermissionError:
                return login_form(request, 'Tài khoản không hoạt động hoặc không khớp danh bạ hiện tại.', username, 403)
            response = RedirectResponse('/', status_code=303)
            response.delete_cookie('baoqs_session')
            response.delete_cookie('baoqs_flow')
            response.set_cookie('baoqs_shared_session', auth.shared_session_cookie(actor, shared_settings),
                                secure=True, httponly=True, samesite='lax', max_age=28800)
            response.set_cookie('baoqs_csrf', secrets.token_urlsafe(32), secure=True, httponly=True,
                                samesite='lax', max_age=28800)
            return response

        if settings is None:
            @app.post('/auth/logout')
            async def shared_logout(request: Request):
                form = await request.form(max_fields=5)
                if not auth.validate_csrf(request, request.headers.get('X-CSRF-Token') or form.get('csrf_token')):
                    raise HTTPException(403, 'Phiên biểu mẫu không hợp lệ.')
                response = RedirectResponse('/login', status_code=303)
                response.delete_cookie('baoqs_shared_session')
                response.delete_cookie('baoqs_session')
                response.delete_cookie('baoqs_csrf')
                return response

    @app.get("/")
    def home(request: Request):
        actor = get_actor(request)
        if not actor:
            target = "/login"
        elif actor.get("can_view_summary"):
            target = "/today"
        elif actor.get("can_manage_holidays"):
            target = "/legacy/holiday"
        else:
            target = "/report" if actor.get("report_unit_ids") else "/legacy/leave"
        return RedirectResponse(target, status_code=303)

    def report_page(request, actor, unit_id, error=None, status=200, saved=False):
        directory = store.directory(actor)
        if unit_id in (None, ""):
            if not directory["report_units"]:
                raise HTTPException(403, "Tài khoản chưa được phân công báo quân số cho đơn vị.")
            unit_id = directory["report_units"][0]["id"]
        data = store.get_report(actor, unit_id, local_today())
        editable = report_editable(actor)
        return render(request, "report.html", {"title": "Báo quân số đơn vị", "page": "report", "actor": actor,
                                               "directory": directory, "data": data, "unit_name": data["unit_name"],
                                               "display_day": data["day"].strftime("%d/%m/%Y"),
                                               "revision": data["report"]["revision"] if data["report"] else 0,
                                               "carried_count": data.get("carried_count", 0),
                                               "editable": editable,
                                               "error": error, "notice": "Đã lưu báo cáo quân số." if saved else None}, status)

    @app.get("/report")
    def report(request: Request, unit_id: str = "", saved: str = ""):
        actor = get_actor(request)
        if actor is None:
            return RedirectResponse("/login", status_code=303)
        return report_page(request, actor, unit_id, saved=saved == "1")

    @app.post("/report")
    async def save_report(request: Request):
        actor = await run_in_threadpool(get_actor, request)
        if actor is None:
            return RedirectResponse("/login", status_code=303)
        form = await request.form(max_fields=5000)
        if not auth.validate_csrf(request, form.get("csrf_token")):
            raise HTTPException(403, "Phiên biểu mẫu không hợp lệ. Vui lòng tải lại trang.")
        if any(len(form.getlist(key)) != 1 for key in form):
            raise HTTPException(400, "Biểu mẫu có trường trùng lặp. Vui lòng tải lại trang.")
        unit_id = form.get("unit_id", "")
        try:
            if not str(unit_id).isdigit() or not str(form.get("expected_revision", "")).isdigit():
                raise ValueError("Thiếu đơn vị hoặc phiên bản báo cáo. Vui lòng tải lại trang.")
            day = parse_day(form.get("day"))
            entries = []
            for key, status in form.items():
                if key.startswith("status_"):
                    identifier = key.removeprefix("status_")
                    if not identifier.isdigit() or status not in STATUSES:
                        raise ValueError("Cán bộ hoặc trạng thái không hợp lệ.")
                    entry = {"user_id": int(identifier), "status": status}
                    if status != "present":
                        loc_key = f"location_{identifier}"
                        from_key = f"absent_from_{identifier}"
                        to_key = f"absent_to_{identifier}"
                        if loc_key in form:
                            loc = str(form.get(loc_key) or "").strip()
                            if len(loc) > 255:
                                raise ValueError("Địa điểm không được vượt quá 255 ký tự.")
                            if loc:
                                entry["location"] = loc
                        if from_key in form or to_key in form:
                            raw_from = str(form.get(from_key) or "").strip()
                            raw_to = str(form.get(to_key) or "").strip()
                            a_from = _parse_iso_day(raw_from) if raw_from else day
                            a_to = _parse_iso_day(raw_to) if raw_to else day
                            if a_to < a_from:
                                raise ValueError("Ngày kết thúc không được nhỏ hơn ngày bắt đầu.")
                            if not (a_from <= day <= a_to):
                                raise ValueError("Thời gian vắng phải bao gồm ngày báo cáo.")
                            entry["absent_from"] = a_from
                            entry["absent_to"] = a_to
                    entries.append(entry)
            await run_in_threadpool(store.save_report, actor, int(unit_id), entries, day=day,
                                    expected_revision=int(form["expected_revision"]))
        except ValueError as error:
            return await run_in_threadpool(report_page, request, actor, unit_id, str(error), 409)
        return RedirectResponse("/report?unit_id=" + str(int(unit_id)) + "&saved=1", status_code=303)

    @app.get("/QuanSoTrongNgay/Index", include_in_schema=False)
    @app.get("/today")
    def today_overview(request: Request):
        actor = get_actor(request)
        if actor is None:
            return RedirectResponse("/login", status_code=303)
        if request.query_params:
            raise HTTPException(400, "Quân số trong ngày chỉ hiển thị hôm nay, không nhận bộ lọc ngày hoặc đơn vị.")
        data = store.daily_overview(actor)
        context = summary_context(data)
        context.update({"title": "Quân số trong ngày", "page": "today", "actor": actor,
                        "display_day": local_today().strftime("%d/%m/%Y")})
        return render(request, "today.html", context)

    @app.get("/summary")
    def summary(request: Request, day: str = "", period: str = "day", unit_id: str = "", person: str = "", month: str = "", start: str = "", end: str = "", page: int = 1):
        actor = get_actor(request)
        if actor is None:
            target = "/auth/login?next=/summary" if app.state.sso_ready else "/login"
            return RedirectResponse(target, status_code=303)
        if not actor.get("can_view_summary"):
            raise HTTPException(403, "Tài khoản chưa có quyền xem tổng hợp quân số.")
        if len(person) > 256 or period not in ("day", "week", "month", "range") or (unit_id and not unit_id.isdigit()) or page < 1:
            raise HTTPException(400, "Bộ lọc không hợp lệ.")
        selected = parse_day(day)
        try:
            summary_kwargs = {}
            if period == "month":
                summary_kwargs["month"] = month or None
            elif period == "range":
                summary_kwargs.update(start=start or None, end=end or None)
            if page != 1:
                summary_kwargs["page"] = page
            data = store.summary(actor, selected, period, unit_id or None, **summary_kwargs)
        except ValueError as error:
            raise HTTPException(400, str(error)) from error
        context = summary_context(data, person.strip())
        context.update({"title": "Tổng hợp quân số toàn viện" if actor["can_view_all"] else "Tổng hợp quân số đơn vị", "page": "summary", "actor": actor,
                        "directory": store.directory(actor), "selected_day": selected.isoformat(),
                        "selected_month": month or selected.strftime("%Y-%m"), "range_start": start or selected.isoformat(),
                        "range_end": end or selected.isoformat(), "period": period,
                        "selected_unit_name": next((u["name"] for u in data["units"] if str(u["id"]) == str(unit_id)), ""),
                        "period_label": {"day": "Trong ngày", "week": "Trong tuần", "month": "Trong tháng", "range": "Khoảng thời gian"}[period],
                        "unit_id": unit_id, "person": person})
        context.update({"page_number": page, "has_previous": data.get("has_previous", False), "has_next": data.get("has_next", False)})
        return render(request, "summary.html", context)

    from .legacy import install_legacy
    from .store import _connect
    install_legacy(app, store, get_actor, render=render, db_factory=_connect, csrf_check=auth.validate_csrf)
    return app


def create_shared_app(store=None, settings=None, mail_client=None):
    """MailLocal password login using the shared live directory and local session."""
    shared_settings = auth.SharedLoginSettings.from_env()
    return create_app(store, settings, shared_settings=shared_settings, mail_client=mail_client)
