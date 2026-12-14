"""OIDC verification against synthetic signed tokens and a closed HTTP transport."""
import json
import time
from urllib.parse import parse_qs

import httpx
import jwt
import pytest
from cryptography.hazmat.primitives.asymmetric import rsa
from fastapi import HTTPException

from staging.auth import AuthSettings, OIDCClient


@pytest.fixture
def provider():
    settings = AuthSettings("https://sso.example", "baoqs", "client-secret",
                            "https://app.example/auth/callback", "s" * 64)
    private = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    public = json.loads(jwt.algorithms.RSAAlgorithm.to_jwk(private.public_key()))
    public.update(kid="synthetic-key", alg="RS256", use="sig")
    now = int(time.time())
    claims = dict(iss=settings.authority, sub="verified-subject", aud=settings.client_id,
                  exp=now + 300, iat=now, nonce="synthetic-nonce")
    userinfo = dict(sub="verified-subject", preferred_username="Fixture.User",
                    name="Fixture User", dmDonViId="obsolete-unit")
    calls = []

    def transport(request):
        calls.append(request)
        path = request.url.path
        if path == "/.well-known/openid-configuration":
            return httpx.Response(200, json=dict(issuer=settings.authority,
                authorization_endpoint=settings.authority + "/connect/authorize",
                token_endpoint=settings.authority + "/connect/token",
                jwks_uri=settings.authority + "/jwks",
                userinfo_endpoint=settings.authority + "/connect/userinfo"))
        if path == "/connect/token":
            values = parse_qs(request.content.decode())
            assert values["grant_type"] == ["authorization_code"]
            assert values["code_verifier"] == ["synthetic-verifier"]
            token = jwt.encode(claims, private, algorithm="RS256", headers={"kid": public["kid"]})
            return httpx.Response(200, json=dict(id_token=token, access_token="synthetic-access"))
        if path == "/jwks":
            return httpx.Response(200, json={"keys": [public]})
        if path == "/connect/userinfo":
            assert request.headers["authorization"] == "Bearer synthetic-access"
            return httpx.Response(200, json=userinfo)
        raise AssertionError("Unexpected endpoint " + path)

    with httpx.Client(transport=httpx.MockTransport(transport)) as http:
        yield OIDCClient(settings, http), claims, userinfo, calls


def test_verified_userinfo_resolves_username_without_directory_grant(provider):
    client, claims, userinfo, calls = provider
    principal = client.callback("synthetic-code", "synthetic-verifier", "synthetic-nonce")
    assert principal.subject == claims["sub"]
    assert principal.username.casefold() == userinfo["preferred_username"].casefold()
    assert len([request for request in calls if request.method == "POST"]) == 1
    assert not any("/v1/sso/users/" in request.url.path for request in calls)


def test_userinfo_subject_must_match_signed_token(provider):
    client, claims, userinfo, calls = provider
    userinfo["sub"] = "different-subject"
    with pytest.raises(HTTPException) as error:
        client.callback("synthetic-code", "synthetic-verifier", "synthetic-nonce")
    assert error.value.status_code == 401


def test_signed_nonce_must_match_browser_flow(provider):
    client, claims, userinfo, calls = provider
    claims["nonce"] = "another-flow"
    with pytest.raises(HTTPException) as error:
        client.callback("synthetic-code", "synthetic-verifier", "synthetic-nonce")
    assert error.value.status_code == 401
    assert not any(request.url.path == "/connect/userinfo" for request in calls)


def test_token_from_clock_running_slightly_ahead_is_accepted(provider):
    client, claims, userinfo, calls = provider
    claims["iat"] = int(time.time()) + 30
    principal = client.callback("synthetic-code", "synthetic-verifier", "synthetic-nonce")
    assert principal.subject == claims["sub"]
    assert principal.username.casefold() == userinfo["preferred_username"].casefold()


def test_token_far_ahead_of_clock_is_still_rejected(provider):
    client, claims, userinfo, calls = provider
    # Must exceed the leeway (120s) to be rejected; 120s would sit exactly on
    # the boundary and be accepted.
    claims["iat"] = int(time.time()) + 180
    with pytest.raises(jwt.exceptions.ImmatureSignatureError):
        client.callback("synthetic-code", "synthetic-verifier", "synthetic-nonce")


def test_missing_username_is_rejected(provider):
    client, claims, userinfo, calls = provider
    userinfo.pop("preferred_username")
    with pytest.raises(HTTPException) as error:
        client.callback("synthetic-code", "synthetic-verifier", "synthetic-nonce")
    assert error.value.status_code == 403


@pytest.mark.parametrize("change", [
    {"preferred_username": ["fixture.user"]},
    {"preferred_username": "   "},
    {"UserName": "different-user"},
    {"is_active": False},
    {"isBlocked": True},
])
def test_invalid_or_inactive_userinfo_denied(provider, change):
    client, claims, userinfo, calls = provider
    userinfo.update(change)
    with pytest.raises(HTTPException) as error:
        client.callback("synthetic-code", "synthetic-verifier", "synthetic-nonce")
    assert error.value.status_code == 403
