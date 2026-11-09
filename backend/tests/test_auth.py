import re

import jwt
import pytest

from app.core.config import settings
from app.core.security import create_admin_token
from app.routes import admin
from tests.conftest import ADMIN_EMAIL, ADMIN_PASSWORD


def _admin_endpoints():
    out = []
    for route in admin.router.routes:
        path = re.sub(r"\{[^}]+\}", "1", route.path)
        for method in route.methods:
            out.append((method, path))
    return out


@pytest.mark.parametrize(("method", "path"), _admin_endpoints())
def test_every_admin_route_requires_auth(client, method, path):
    r = client.request(method, path, json={})
    assert r.status_code == 401, f"{method} {path} is not protected"


def test_admin_router_is_not_empty():
    assert len(_admin_endpoints()) >= 10


def test_login_rejects_wrong_password(client):
    r = client.post("/api/admin/login", json={"email": ADMIN_EMAIL, "password": "nope"})
    assert r.status_code == 401
    assert "ss_admin" not in r.cookies


def test_login_rejects_wrong_email(client):
    r = client.post("/api/admin/login", json={"email": "other@x.io", "password": ADMIN_PASSWORD})
    assert r.status_code == 401


def test_login_sets_httponly_cookie_and_me_works(client):
    r = client.post("/api/admin/login", json={"email": ADMIN_EMAIL.upper(), "password": ADMIN_PASSWORD})
    assert r.status_code == 200
    assert "httponly" in r.headers["set-cookie"].lower()
    me = client.get("/api/admin/me")
    assert me.status_code == 200
    assert me.json()["email"] == ADMIN_EMAIL


def test_cookie_auth_blocks_cross_origin_writes(admin_client):
    admin_client.headers["Origin"] = "https://evil.test"
    assert admin_client.post("/api/admin/pipeline/run").status_code == 403
    del admin_client.headers["Origin"]
    assert admin_client.post("/api/admin/issues", json={"edition": "free_weekly"}).status_code == 403


def test_cookie_auth_allows_same_origin_referer(admin_client):
    del admin_client.headers["Origin"]
    admin_client.headers["Referer"] = "http://testserver/admin"
    r = admin_client.post("/api/admin/issues", json={"edition": "nope"})
    assert r.status_code == 400  # got past auth + CSRF to validation


def test_bearer_token(client):
    token = create_admin_token()
    r = client.get("/api/admin/me", headers={"Authorization": f"Bearer {token}"})
    assert r.status_code == 200


def test_forged_or_tampered_tokens_rejected(client):
    forged = jwt.encode({"sub": ADMIN_EMAIL, "role": "admin"}, "wrong-secret", algorithm="HS256")
    assert client.get("/api/admin/me", headers={"Authorization": f"Bearer {forged}"}).status_code == 401
    none_alg = jwt.encode({"sub": ADMIN_EMAIL, "role": "admin"}, key=None, algorithm="none")
    assert client.get("/api/admin/me", headers={"Authorization": f"Bearer {none_alg}"}).status_code == 401
    client.cookies.set("ss_admin", forged)
    assert client.get("/api/admin/me").status_code == 401


def test_token_for_other_subject_rejected(client):
    other = jwt.encode(
        {"sub": "someone@x.io", "role": "admin", "exp": 9999999999}, settings.SECRET_KEY, algorithm="HS256"
    )
    assert client.get("/api/admin/me", headers={"Authorization": f"Bearer {other}"}).status_code == 401


def test_logout_clears_cookie(admin_client):
    r = admin_client.post("/api/admin/logout")
    assert r.status_code == 200
    assert admin_client.get("/api/admin/me").status_code == 401


def test_health(client):
    assert client.get("/health").json() == {"status": "ok"}
    assert client.get("/health/ready").json() == {"status": "ready"}
    assert "x-request-id" in client.get("/health").headers
