"""Explicit interactive preview entrypoint. It refuses every database except baoqs_ui_test.

Run separately from production with ``uvicorn staging.preview:create_preview_app --factory``.
All identities below must already exist in the isolated synthetic database.
"""
from __future__ import annotations

import hashlib
import hmac
import json
import os
import secrets
import time

import psycopg
from fastapi import HTTPException, Request
from fastapi.responses import RedirectResponse
from starlette.concurrency import run_in_threadpool

from . import auth
from .app import create_app

ISSUER = "https://baoqs-preview.invalid"
ROLES = tuple(dict(key=key, id=user_id, username=username, label=username, subject="preview-" + key) for key, user_id, username in (
    ("ordinary", 1, "demo.unit"),
    ("planner", 2, "demo.planner"),
    ("director", 3, "demo.director"),
    ("admin", 4, "admin"),
    ("staff", 5, "demo.staff"),
    ("section", 13, "demo.phong"),
    ("sibling", 14, "demo.phong2"),
))


def assert_preview_database():
    dsn = os.environ.get("DATABASE_URL")
    if not dsn:
        raise RuntimeError("Interactive preview requires the separate baoqs_ui_test database.")
    with psycopg.connect(dsn) as connection:
        name = connection.execute("SELECT current_database()").fetchone()[0]
    if name != "baoqs_ui_test":
        raise RuntimeError("Interactive preview refuses to connect outside baoqs_ui_test.")


class PreviewStore:
    def __init__(self, backend):
        self.backend = backend

    @staticmethod
    def check_actor(actor):
        if not actor or not any(actor["id"] == role["id"] and actor["username"] == role["username"] for role in ROLES):
            raise PermissionError("Tài khoản không thuộc dữ liệu mẫu được phép thử nghiệm.")
        return actor

    def bind_identity(self, *args):
        raise PermissionError("Bản thử nghiệm sử dụng trình chọn vai trò.")

    def load_actor(self, issuer, subject):
        role = next((role for role in ROLES if role["subject"] == subject), None)
        if issuer != ISSUER or role is None:
            return None
        actor = self.backend.load_actor(issuer, subject)
        if actor and (actor["id"] != role["id"] or actor["username"] != role["username"]):
            raise PermissionError("Định danh dữ liệu mẫu không khớp vai trò.")
        return self.check_actor(actor) if actor else None

    def directory(self, actor):
        return self.backend.directory(self.check_actor(actor))

    def get_report(self, actor, *args, **kwargs):
        return self.backend.get_report(self.check_actor(actor), *args, **kwargs)

    def save_report(self, actor, *args, **kwargs):
        return self.backend.save_report(self.check_actor(actor), *args, **kwargs)

    def summary(self, actor, *args, **kwargs):
        return self.backend.summary(self.check_actor(actor), *args, **kwargs)

    def daily_overview(self, actor):
        return self.backend.daily_overview(self.check_actor(actor))


def create_preview_app(store_backend=None):
    assert_preview_database()
    if store_backend is None:
        from . import store as store_backend
    os.environ["PLANNER_LOGIN"] = "demo.planner"
    backend = PreviewStore(store_backend)
    # These keys exist only in this preview process. No SSO provider is contacted.
    settings = auth.AuthSettings(ISSUER, "baoqs-interactive-preview", secrets.token_urlsafe(32),
                                 "https://baoqs-preview.invalid/auth/callback", secrets.token_urlsafe(48))
    app = create_app(backend, settings)
    app.state.sso_ready = False
    app.state.ui_context = {"preview_mode": True}
    app.state.preview_mode = True
    verifiers = json.loads(os.environ["BAOQS_TEST_PASSWORD_HASHES"])
    for role in ROLES:
        salt, digest = verifiers[role["username"]].split(":")
        if len(bytes.fromhex(salt)) < 16 or len(bytes.fromhex(digest)) != 32:
            raise RuntimeError("Invalid test account verifier")

    @app.middleware("http")
    async def preview_auth_boundary(request, call_next):
        if request.url.path == "/preview" or request.url.path.startswith("/api/auth/sso/") or (
            request.url.path.startswith("/auth/") and request.url.path != "/auth/logout"
        ):
            return RedirectResponse("/login", status_code=303)
        return await call_next(request)

    @app.post("/login")
    async def login_with_password(request: Request):
        form = await request.form(max_fields=5)
        if not auth.validate_csrf(request, form.get("csrf_token")):
            raise HTTPException(403, "Phiên đăng nhập đã hết hạn. Vui lòng mở lại trang đăng nhập.")
        username = str(form.get("username", "")).strip().lower()
        password = str(form.get("password", ""))
        role = next((row for row in ROLES if row["username"] == username), None)
        salt, digest = verifiers.get(username, verifiers["demo.unit"]).split(":")
        if len(password) > 256:
            raise HTTPException(400, "Mật khẩu quá dài.")
        derived = await run_in_threadpool(hashlib.pbkdf2_hmac, "sha256", password.encode(), bytes.fromhex(salt), 600000)
        if not hmac.compare_digest(derived.hex(), digest) or role is None:
            return app.state.login_form(request, "Tên đăng nhập hoặc mật khẩu chưa đúng.", username, 401)
        actor = backend.load_actor(ISSUER, role["subject"])
        if actor is None or actor["id"] != role["id"] or actor["username"] != role["username"]:
            raise HTTPException(503, "Tài khoản dữ liệu mẫu chưa được khởi tạo đúng.")
        payload = auth._b64(json.dumps({"sub": role["subject"], "iss": ISSUER,
                                       "exp": int(time.time()) + 3600}, separators=(",", ":")).encode())
        response = RedirectResponse("/", status_code=303)
        response.set_cookie("baoqs_session", payload + "." + auth._sign(payload, settings.session_secret),
                            secure=True, httponly=True, samesite="lax", max_age=3600)
        response.set_cookie("baoqs_csrf", secrets.token_urlsafe(32), secure=True, httponly=True,
                            samesite="lax", max_age=3600)
        return response

    return app
