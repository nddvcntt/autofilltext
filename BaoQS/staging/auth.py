"""BaoQS SSO authentication primitives.

The module is deliberately independent of the legacy BaoQS database. The
application supplies the local account lookup callback after OIDC verification.
"""
from __future__ import annotations

import base64
import hashlib
import hmac
import json
import os
import secrets
import time
from dataclasses import dataclass
from typing import Any, Callable, Dict, Optional
from urllib.parse import urlencode
from urllib.parse import urlparse

import httpx
import jwt
from fastapi import APIRouter, HTTPException, Request
from fastapi.responses import RedirectResponse


@dataclass(frozen=True)
class AuthSettings:
    authority: str
    client_id: str
    client_secret: str
    callback_url: str
    session_secret: str
    verify_tls: bool = True

    @classmethod
    def from_env(cls) -> "AuthSettings":
        values = {
            "authority": os.getenv("BAOQS_SSO_AUTHORITY", "").rstrip("/"),
            "client_id": os.getenv("BAOQS_SSO_CLIENT_ID", ""),
            "client_secret": os.getenv("BAOQS_SSO_CLIENT_SECRET", ""),
            "callback_url": os.getenv("BAOQS_SSO_CALLBACK_URL", ""),
            "session_secret": os.getenv("BAOQS_SESSION_SECRET", ""),
        }
        if not all(values.values()):
            raise RuntimeError("BAOQS_SSO_AUTHORITY, BAOQS_SSO_CLIENT_ID, BAOQS_SSO_CLIENT_SECRET, BAOQS_SSO_CALLBACK_URL and BAOQS_SESSION_SECRET are required")
        if not values["authority"].startswith("https://") or not values["callback_url"].startswith("https://"):
            raise RuntimeError("BaoQS SSO endpoints must use HTTPS")
        if os.getenv("BAOQS_SSO_VERIFY_TLS", "1") == "0":
            raise RuntimeError("TLS verification cannot be disabled for BaoQS SSO")
        return cls(**values, verify_tls=True)


@dataclass(frozen=True)
class SharedLoginSettings:
    mail_login_url: str
    session_secret: str

    @classmethod
    def from_env(cls):
        endpoint = os.environ.get('BAOQS_MAIL_LOGIN_URL', '')
        secret = os.environ.get('BAOQS_SESSION_SECRET', '')
        parsed = urlparse(endpoint)
        if (parsed.scheme != 'https' or not parsed.hostname or parsed.username or parsed.password
                or parsed.path != '/api/auth/login' or parsed.query or parsed.fragment):
            raise RuntimeError('BAOQS_MAIL_LOGIN_URL must be a fixed HTTPS /api/auth/login endpoint')
        if len(secret) < 32:
            raise RuntimeError('BAOQS_SESSION_SECRET must contain at least 32 characters')
        return cls(endpoint, secret)


class SharedLoginError(Exception):
    def __init__(self, status_code, message):
        super().__init__(message)
        self.status_code = status_code


class MailLoginClient:
    def __init__(self, settings, http=None):
        self.settings = settings
        self.http = http

    def login(self, username, password):
        try:
            if self.http is not None:
                response = self.http.post(self.settings.mail_login_url, json={'username': username, 'password': password}, follow_redirects=False)
            else:
                with httpx.Client(timeout=10, verify=True, follow_redirects=False, trust_env=False) as client:
                    response = client.post(self.settings.mail_login_url, json={'username': username, 'password': password})
        except httpx.HTTPError:
            raise SharedLoginError(503, 'Dịch vụ đăng nhập tạm thời chưa sẵn sàng. Vui lòng thử lại sau.') from None
        if response.status_code in (401, 403, 429):
            messages = {401: 'Tên đăng nhập hoặc mật khẩu chưa đúng.',
                        403: 'Tài khoản đã bị vô hiệu hóa hoặc chưa được phép đăng nhập.',
                        429: 'Tài khoản đang tạm khóa do đăng nhập sai. Vui lòng thử lại sau.'}
            raise SharedLoginError(response.status_code, messages[response.status_code])
        if response.status_code != 200:
            raise SharedLoginError(503, 'Dịch vụ đăng nhập tạm thời chưa sẵn sàng. Vui lòng thử lại sau.')
        try:
            data = response.json()
            profile = data['user']
            unit = profile['unit_id']
            if (not isinstance(profile, dict) or profile.get('username') != username
                    or type(unit) is not int or unit <= 0
                    or profile.get('is_active') is False or profile.get('is_blocked') is True):
                raise ValueError
            remote_id = profile.get('id')
            if remote_id is not None and (type(remote_id) is not int or remote_id <= 0):
                raise ValueError
            return {'username': username, 'unit_id': unit, 'id': remote_id}
        except (ValueError, KeyError, TypeError):
            raise SharedLoginError(503, 'Thông tin tài khoản từ dịch vụ đăng nhập không hợp lệ.') from None


def shared_session_cookie(actor, settings):
    encoded = _b64(json.dumps({'kind': 'baoqs-shared-mail', 'id': actor['id'], 'username': actor['username'],
                               'exp': int(time.time()) + 28800}, separators=(',', ':')).encode())
    return encoded + '.' + _sign(encoded, settings.session_secret)


def read_shared_session(request, settings):
    raw = request.cookies.get('baoqs_shared_session', '')
    try:
        encoded, signature = raw.rsplit('.', 1)
        if not hmac.compare_digest(signature, _sign(encoded, settings.session_secret)):
            return None
        data = json.loads(_unb64(encoded).decode('utf-8'))
        if (not isinstance(data, dict) or data.get('kind') != 'baoqs-shared-mail'
                or type(data.get('id')) is not int or data['id'] <= 0
                or not isinstance(data.get('username'), str) or not 0 < len(data['username']) <= 128
                or type(data.get('exp')) is not int or data['exp'] <= int(time.time())):
            return None
        return {'id': data['id'], 'username': data['username']}
    except (ValueError, UnicodeDecodeError, KeyError, TypeError):
        return None


@dataclass(frozen=True)
class Principal:
    subject: str
    username: str
    full_name: str
    unit_id: str
    claims: Dict[str, Any]


def _b64(data: bytes) -> str:
    return base64.urlsafe_b64encode(data).rstrip(b"=").decode("ascii")


def _unb64(value: str) -> bytes:
    return base64.urlsafe_b64decode(value + "=" * (-len(value) % 4))


class OIDCClient:
    def __init__(self, settings: AuthSettings, http: Optional[httpx.Client] = None):
        self.settings = settings
        self.http = http or httpx.Client(timeout=10, verify=settings.verify_tls, follow_redirects=False)

    def discovery(self) -> Dict[str, Any]:
        response = self.http.get(self.settings.authority + "/.well-known/openid-configuration")
        response.raise_for_status()
        data = response.json()
        if data.get("issuer", "").rstrip("/") != self.settings.authority:
            raise RuntimeError("SSO discovery issuer mismatch")
        for key in ("authorization_endpoint", "token_endpoint", "jwks_uri", "userinfo_endpoint"):
            endpoint = str(data.get(key, ""))
            if not endpoint.startswith("https://") or urlparse(endpoint).netloc != urlparse(self.settings.authority).netloc:
                raise RuntimeError("SSO discovery contains a non-HTTPS endpoint")
        return data

    def authorize_url(self, state: str, nonce: str, verifier: str, prompt: str = "") -> str:
        endpoint = self.discovery()["authorization_endpoint"]
        query = {"client_id": self.settings.client_id, "response_type": "code", "redirect_uri": self.settings.callback_url,
                 "scope": "openid profile", "state": state, "nonce": nonce,
                 "code_challenge": _b64(hashlib.sha256(verifier.encode("ascii")).digest()), "code_challenge_method": "S256"}
        if prompt:
            query["prompt"] = prompt
        return endpoint + "?" + urlencode(query)

    def callback(self, code: str, verifier: str, nonce: str) -> Principal:
        discovery = self.discovery()
        response = self.http.post(discovery["token_endpoint"], data={"grant_type": "authorization_code", "code": code,
            "redirect_uri": self.settings.callback_url, "client_id": self.settings.client_id,
            "client_secret": self.settings.client_secret, "code_verifier": verifier})
        response.raise_for_status()
        payload = response.json()
        token = payload.get("id_token")
        if not token:
            raise HTTPException(502, "SSO did not return an id_token")
        header = jwt.get_unverified_header(token)
        key = next((k for k in self.http.get(discovery["jwks_uri"]).json().get("keys", []) if k.get("kid") == header.get("kid")), None)
        if not key:
            raise HTTPException(401, "Unknown SSO signing key")
        claims = jwt.decode(token, jwt.algorithms.RSAAlgorithm.from_jwk(json.dumps(key)), algorithms=["RS256"],
            audience=self.settings.client_id, issuer=self.settings.authority, options={"require": ["exp", "iat", "iss", "sub", "nonce"]},
            leeway=120)
        if not hmac.compare_digest(str(claims.get("nonce", "")), nonce):
            raise HTTPException(401, "SSO nonce mismatch")
        if claims.get("azp", self.settings.client_id) != self.settings.client_id or (
            isinstance(claims["aud"], list) and len(claims["aud"]) > 1 and not claims.get("azp")
        ):
            raise HTTPException(401, "SSO authorized party mismatch")
        access = payload.get("access_token")
        if not access:
            raise HTTPException(502, "SSO access token missing")
        ui = self.http.get(discovery["userinfo_endpoint"], headers={"Authorization": "Bearer " + access})
        ui.raise_for_status()
        userinfo = ui.json()
        if not isinstance(userinfo, dict) or userinfo.get("sub") != claims["sub"]:
            raise HTTPException(401, "SSO userinfo subject mismatch")
        names = [userinfo[key] for key in ("preferred_username", "UserName") if key in userinfo]
        if not names or any(not isinstance(name, str) or not name.strip() or len(name) > 128 for name in names):
            raise HTTPException(403, "SSO username missing or invalid")
        username = names[0].strip()
        token_names = [claims[key] for key in ("preferred_username", "UserName") if key in claims]
        if any(not isinstance(name, str) or name.strip().casefold() != username.casefold()
               for name in names + token_names):
            raise HTTPException(403, "SSO username claims mismatch")
        if userinfo.get("is_active") is False or userinfo.get("isBlocked") is True:
            raise HTTPException(403, "SSO account inactive")
        full_name = userinfo.get("name")
        return Principal(claims["sub"], username, full_name if isinstance(full_name, str) else username, "", dict(claims))


def create_auth_router(settings: AuthSettings, lookup: Callable[[Principal], Optional[Dict[str, Any]]]) -> APIRouter:
    router = APIRouter(prefix="/auth", tags=["auth"])
    client = OIDCClient(settings)
    flows: Dict[str, tuple] = {}

    @router.get("/login")
    def login(request: Request, prompt: str = "", next: str = "/"):
        if next not in ("/", "/today", "/summary"):
            raise HTTPException(400, "Invalid SSO destination")
        now = time.time()
        for old_state, flow in list(flows.items()):
            if now - flow[2] > 600:
                flows.pop(old_state, None)
        state, nonce, verifier = secrets.token_urlsafe(32), secrets.token_urlsafe(32), secrets.token_urlsafe(48)
        flows[state] = (nonce, verifier, time.time(), next)
        response = RedirectResponse(client.authorize_url(state, nonce, verifier, prompt))
        response.delete_cookie("baoqs_session")
        response.delete_cookie("baoqs_shared_session")
        response.set_cookie("baoqs_flow", state, httponly=True, secure=True, samesite="lax", max_age=600)
        return response

    @router.get("/callback")
    def callback(request: Request, code: str = "", state: str = "", error: str = ""):
        state_cookie = request.cookies.get("baoqs_flow")
        if error or not code or not state or not state_cookie or not hmac.compare_digest(state_cookie, state):
            raise HTTPException(400, "Invalid or expired SSO flow")
        flow = flows.pop(state, None)
        if not flow or time.time() - flow[2] > 600:
            raise HTTPException(400, "Invalid or expired SSO flow")
        principal = client.callback(code, flow[1], flow[0])
        account = lookup(principal)
        if not account:
            raise HTTPException(403, "SSO account is not registered for BaoQS")
        response = RedirectResponse(flow[3])
        response.delete_cookie("baoqs_flow")
        response.delete_cookie("baoqs_shared_session")
        session = _b64(json.dumps({"sub": principal.subject, "iss": settings.authority, "id": account["id"], "username": account["username"], "exp": int(time.time()) + 28800}, separators=(",", ":")).encode())
        response.set_cookie("baoqs_session", session + "." + _sign(session, settings.session_secret), httponly=True, secure=True, samesite="lax", max_age=28800)
        response.set_cookie("baoqs_csrf", secrets.token_urlsafe(32), secure=True, samesite="lax", max_age=28800)
        return response

    @router.post("/logout")
    async def logout(request: Request):
        csrf = request.headers.get("X-CSRF-Token")
        if not csrf:
            form = await request.form()
            csrf = form.get("csrf_token")
        if not validate_csrf(request, csrf):
            raise HTTPException(403, "CSRF validation failed")
        response = RedirectResponse("/login", status_code=303)
        response.delete_cookie("baoqs_session")
        response.delete_cookie("baoqs_shared_session")
        response.delete_cookie("baoqs_csrf")
        return response

    return router


def _sign(value: str, secret: str) -> str:
    return _b64(hmac.new(secret.encode(), value.encode(), hashlib.sha256).digest())


def read_session(request: Request, settings: AuthSettings) -> Optional[Dict[str, Any]]:
    """Verify the local session cookie and return only its short-lived identity claims."""
    raw = request.cookies.get("baoqs_session", "")
    if "." not in raw:
        return None
    encoded, signature = raw.rsplit(".", 1)
    if not hmac.compare_digest(signature, _sign(encoded, settings.session_secret)):
        return None
    try:
        data = json.loads(_unb64(encoded).decode("utf-8"))
    except (ValueError, UnicodeDecodeError, json.JSONDecodeError):
        return None
    if (not isinstance(data, dict) or data.get("iss") != settings.authority
            or not isinstance(data.get("sub"), str) or not data["sub"]
            or type(data.get("exp")) is not int or data["exp"] <= int(time.time())):
        return None
    identity = {"issuer": data["iss"], "subject": data["sub"]}
    if "id" in data or "username" in data:
        if (type(data.get("id")) is not int or data["id"] <= 0
                or not isinstance(data.get("username"), str) or not 0 < len(data["username"]) <= 128):
            return None
        identity.update(id=data["id"], username=data["username"])
    return identity


def csrf_token(request: Request) -> str:
    return request.cookies.get("baoqs_csrf", "")


def validate_csrf(request: Request, supplied: Optional[str]) -> bool:
    expected = request.cookies.get("baoqs_csrf", "")
    return bool(expected and supplied and hmac.compare_digest(expected, supplied))
