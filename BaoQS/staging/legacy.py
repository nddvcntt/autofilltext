"""Scoped registration routes preserving BaoQS leave, duty, outing and holiday workflows."""
from __future__ import annotations

from datetime import date, datetime
from pathlib import Path
from zoneinfo import ZoneInfo

from fastapi import APIRouter, HTTPException, Request
from fastapi.responses import RedirectResponse
from fastapi.templating import Jinja2Templates

from .auth import validate_csrf

KINDS = {
    "leave": ("Đăng ký nghỉ phép", "baoqs.leave_request"),
    "duty": ("Đăng ký công tác", "baoqs.duty_request"),
    "outing": ("Đăng ký ra ngoài", "baoqs.outing_request"),
    "holiday": ("Quản lý ngày lễ", "baoqs.holiday"),
}


def _now():
    return datetime.now(ZoneInfo("Asia/Ho_Chi_Minh"))


def _date(value):
    try:
        result = date.fromisoformat(value)
        if result.isoformat() != value:
            raise ValueError
        return result
    except (TypeError, ValueError):
        raise HTTPException(400, "Ngày không hợp lệ. Vui lòng nhập lại.") from None


def _text(form, key, limit=256):
    raw = form.get(key)
    if not isinstance(raw, str) or not raw.strip() or len(raw.strip()) > limit:
        raise HTTPException(400, "Điền đầy đủ thông tin, tối đa " + str(limit) + " ký tự mỗi trường.")
    return raw.strip()


def _admin(connection, actor):
    return connection.execute("""SELECT u.id FROM public.users u LEFT JOIN baoqs.admins a ON a.user_id=u.id
        WHERE u.id=%s AND u.is_active AND (a.user_id IS NOT NULL OR (u.username='admin' AND u.role='admin'))""",
                              (actor["id"],)).fetchone() is not None


def install_legacy(app, store, get_actor, render=None, db_factory=None, csrf_check=None):
    router = APIRouter(prefix="/legacy", tags=["legacy"])
    templates = Jinja2Templates(directory=str(Path(__file__).parent / "templates"))

    def db():
        factory = db_factory or getattr(store, "_connect", None)
        if factory is None:
            raise HTTPException(503, "Chức năng đăng ký chưa kết nối kho dữ liệu. Vui lòng liên hệ quản trị viên.")
        return factory()

    async def checked_form(request):
        form = await request.form(max_fields=20)
        if any(len(form.getlist(key)) != 1 for key in form):
            raise HTTPException(400, "Biểu mẫu có trường trùng lặp. Vui lòng tải lại trang.")
        check = csrf_check or validate_csrf
        token = form.get("csrf_token")
        if not isinstance(token, str) or not check(request, token):
            raise HTTPException(403, "Phiên biểu mẫu không hợp lệ. Vui lòng tải lại trang.")
        return form

    def kind_table(kind):
        if kind not in KINDS:
            raise HTTPException(404, "Không tìm thấy chức năng đăng ký.")
        return KINDS[kind][1]

    @router.get("")
    def index(request: Request):
        return RedirectResponse("/legacy/leave" if get_actor(request) else "/login", status_code=303)

    @router.get("/{kind}")
    def page(request: Request, kind: str):
        table = kind_table(kind)
        actor = get_actor(request)
        if not actor:
            return RedirectResponse("/login", status_code=303)
        now = _now()
        with db() as connection:
            is_admin = _admin(connection, actor) if kind == "holiday" else False
            if kind == "holiday":
                rows = connection.execute("SELECT day,reason FROM baoqs.holiday ORDER BY day DESC LIMIT 100").fetchall()
            elif kind == "outing":
                rows = connection.execute("SELECT id,day,from_hour,to_hour,pass_no,destination,work FROM baoqs.outing_request WHERE user_id=%s ORDER BY day DESC,from_hour DESC,id DESC LIMIT 100",
                                          (actor["id"],)).fetchall()
            else:
                rows = connection.execute("SELECT * FROM " + table + " WHERE user_id=%s ORDER BY from_day DESC,id DESC LIMIT 100", (actor["id"],)).fetchall()
        history = []
        for row in rows:
            item = dict(row)
            if kind == "holiday":
                item["can_delete"] = is_admin
            elif kind == "outing":
                item["can_delete"] = item["day"] > now.date() or (item["day"] == now.date() and item["from_hour"] > now.hour)
            else:
                item["can_delete"] = item["from_day"] >= now.date()
            history.append(item)
        context = {"actor": actor, "title": KINDS[kind][0], "page": "legacy-" + kind, "kind": kind,
                   "kinds": KINDS, "history": history, "is_admin": is_admin, "today": now.date().isoformat(),
                   "next_hour": min(max(now.hour + 1, 8), 17), "csrf_token": request.cookies.get("baoqs_csrf", ""),
                   "notice": "Đã lưu thay đổi." if request.query_params.get("saved") == "1" else None}
        if render is not None:
            return render(request, "legacy.html", context)
        context["request"] = request
        return templates.TemplateResponse(request=request, name="legacy.html", context=context)

    @router.post("/{kind}")
    async def save(request: Request, kind: str):
        table = kind_table(kind)
        actor = get_actor(request)
        if not actor:
            return RedirectResponse("/login", status_code=303)
        form = await checked_form(request)
        now = _now()
        with db() as connection:
            if kind == "holiday":
                if not _admin(connection, actor):
                    raise HTTPException(403, "Chỉ quản trị viên được quản lý ngày lễ.")
                day, reason = _date(form.get("day")), _text(form, "reason")
                connection.execute("INSERT INTO baoqs.holiday(day,reason,created_by) VALUES(%s,%s,%s) ON CONFLICT(day) DO UPDATE SET reason=EXCLUDED.reason",
                                   (day, reason, actor["id"]))
            elif kind == "outing":
                day = _date(form.get("day"))
                try:
                    start, end = int(form.get("from_hour", "")), int(form.get("to_hour", ""))
                except (TypeError, ValueError):
                    raise HTTPException(400, "Giờ ra ngoài không hợp lệ.") from None
                if day != now.date() or not 8 <= start <= end <= 17 or start <= now.hour:
                    raise HTTPException(400, "Đăng ký giờ ra ngoài từ 8 đến 17 giờ trong hôm nay, bắt đầu sau giờ hiện tại.")
                pass_no, destination, work = _text(form, "pass_no", 50), _text(form, "destination"), _text(form, "work")
                connection.execute("SELECT pg_advisory_xact_lock(%s)", (actor["id"],))
                overlap = connection.execute("SELECT id FROM baoqs.outing_request WHERE user_id=%s AND day=%s AND from_hour<=%s AND to_hour>=%s LIMIT 1",
                                             (actor["id"], day, end, start)).fetchone()
                if overlap:
                    raise HTTPException(409, "Tài khoản đã đăng ký ra ngoài trong khoảng giờ này.")
                connection.execute("INSERT INTO baoqs.outing_request(user_id,day,from_hour,to_hour,pass_no,destination,work) VALUES(%s,%s,%s,%s,%s,%s,%s)",
                                   (actor["id"], day, start, end, pass_no, destination, work))
            else:
                start, end = _date(form.get("from_day")), _date(form.get("to_day"))
                if start < now.date() or end < start:
                    raise HTTPException(400, "Ngày bắt đầu phải từ hôm nay và ngày kết thúc không được trước ngày bắt đầu.")
                location = _text(form, "location")
                work = _text(form, "work") if kind == "duty" else None
                connection.execute("SELECT pg_advisory_xact_lock(%s)", (actor["id"],))
                overlap = connection.execute("SELECT id FROM " + table + " WHERE user_id=%s AND from_day<=%s AND to_day>=%s LIMIT 1",
                                             (actor["id"], end, start)).fetchone()
                if overlap:
                    raise HTTPException(409, "Tài khoản đã có đăng ký trong khoảng ngày này.")
                if kind == "duty":
                    connection.execute("INSERT INTO baoqs.duty_request(user_id,from_day,to_day,location,work) VALUES(%s,%s,%s,%s,%s)",
                                       (actor["id"], start, end, location, work))
                else:
                    connection.execute("INSERT INTO baoqs.leave_request(user_id,from_day,to_day,location) VALUES(%s,%s,%s,%s)",
                                       (actor["id"], start, end, location))
        return RedirectResponse("/legacy/" + kind + "?saved=1", status_code=303)

    @router.post("/{kind}/{record_id}/delete")
    async def delete(request: Request, kind: str, record_id: str):
        table = kind_table(kind)
        actor = get_actor(request)
        if not actor:
            return RedirectResponse("/login", status_code=303)
        await checked_form(request)
        now = _now()
        with db() as connection:
            if kind == "holiday":
                if not _admin(connection, actor):
                    raise HTTPException(403, "Chỉ quản trị viên được xóa ngày lễ.")
                result = connection.execute("DELETE FROM baoqs.holiday WHERE day=%s", (_date(record_id),))
            else:
                if not record_id.isdigit() or not 0 < int(record_id) <= 9223372036854775807:
                    raise HTTPException(400, "Mã đăng ký không hợp lệ.")
                if kind == "outing":
                    result = connection.execute("DELETE FROM baoqs.outing_request WHERE id=%s AND user_id=%s AND (day>%s OR (day=%s AND from_hour>%s))",
                                                (int(record_id), actor["id"], now.date(), now.date(), now.hour))
                else:
                    result = connection.execute("DELETE FROM " + table + " WHERE id=%s AND user_id=%s AND from_day>=%s",
                                                (int(record_id), actor["id"], now.date()))
            if result.rowcount != 1:
                raise HTTPException(404, "Không tìm thấy đăng ký có quyền xóa hoặc đăng ký đã bắt đầu.")
        return RedirectResponse("/legacy/" + kind + "?saved=1", status_code=303)

    app.include_router(router)
    return router

