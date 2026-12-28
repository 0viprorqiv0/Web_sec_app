"""Offline portal tests. No listeners, external processes or network access."""

import hashlib
import re
import secrets
import time
from unittest.mock import patch

import pytest

from portal import create_app

HTTPS = "https://localhost:1000"
HTTP = "http://localhost:1001"


@pytest.fixture()
def client():
    key = secrets.token_urlsafe(24)
    app = create_app(hashlib.sha256(key.encode()).hexdigest())
    app.config.update(TESTING=True)
    browser = app.test_client()
    browser.demo_key = key
    return browser


def token(page):
    return re.search(rb'name="csrf_token" value="([^"]+)"', page.data)[1].decode()


def login(client):
    csrf = token(client.get("/login", base_url=HTTPS))
    data = {"student_id": "student01", "password": client.demo_key, "csrf_token": csrf}
    response = client.post("/login", data=data, base_url=HTTPS)
    assert response.status_code == 303 and response.location == "/timetable"
    return csrf


def test_cookie_and_headers(client):
    page = client.get("/login", base_url=HTTPS, headers={"X-Lab-Profile": "baseline"})
    assert page.status_code == 200
    for flag in (
        "Secure",
        "HttpOnly",
        "SameSite=Strict",
        "__Host-tls-portal=",
        "Path=/",
    ):
        assert flag in page.headers["Set-Cookie"]
    assert page.headers["Cache-Control"] == "no-store"
    assert "frame-ancestors 'none'" in page.headers["Content-Security-Policy"]
    assert page.headers["X-Content-Type-Options"] == "nosniff"
    assert page.headers["Referrer-Policy"] == "no-referrer"
    assert "form-action 'self'" in page.headers["Content-Security-Policy"]
    assert "object-src 'none'" in page.headers["Content-Security-Policy"]
    assert "script-src 'none'" in page.headers["Content-Security-Policy"]
    assert "unsafe-inline" not in page.headers["Content-Security-Policy"]
    assert client.demo_key.encode() not in page.data
    assert client.get("/static/portal.css", base_url=HTTPS).status_code == 200


def test_session_lifecycle(client):
    assert client.get("/timetable", base_url=HTTPS).location == "/login"
    old = login(client)
    page = client.get("/timetable", base_url=HTTPS)
    assert page.status_code == 200 and b"Web Security" in page.data
    assert token(page) != old
    assert client.get("/logout", base_url=HTTPS).status_code == 405
    assert (
        client.post("/logout", data={"csrf_token": old}, base_url=HTTPS).status_code
        == 403
    )
    response = client.post("/logout", data={"csrf_token": token(page)}, base_url=HTTPS)
    assert response.status_code == 303
    assert client.get("/timetable", base_url=HTTPS).location == "/login"


def test_expired_signed_session_requires_login(client):
    login(client)
    name = client.application.config["SESSION_COOKIE_NAME"]
    cookie = client.get_cookie(name)
    assert cookie is not None and cookie.expires is not None

    serializer = client.application.session_interface.get_signing_serializer(
        client.application
    )
    assert serializer is not None
    session_data = serializer.loads(cookie.value)
    old_timestamp = (
        int(time.time())
        - int(client.application.permanent_session_lifetime.total_seconds())
        - 1
    )
    with patch.object(serializer.signer, "get_timestamp", return_value=old_timestamp):
        expired_cookie = serializer.dumps(session_data)

    client.set_cookie(name, expired_cookie, domain="localhost")
    response = client.get("/timetable", base_url=HTTPS)
    assert response.status_code == 302 and response.location == "/login"
    assert b"Web Security" not in response.data


def test_tampered_signed_session_requires_login(client):
    login(client)
    name = client.application.config["SESSION_COOKIE_NAME"]
    cookie = client.get_cookie(name)
    assert cookie is not None

    tampered = cookie.value[:-1] + ("A" if cookie.value[-1] != "A" else "B")
    client.set_cookie(name, tampered, domain="localhost")

    response = client.get("/timetable", base_url=HTTPS)
    assert response.status_code == 302 and response.location == "/login"


def test_login_logs_never_include_credentials_or_csrf(client, caplog):
    with caplog.at_level("INFO"):
        csrf = token(client.get("/login", base_url=HTTPS))
        client.post(
            "/login",
            base_url=HTTPS,
            data={
                "student_id": "student01",
                "password": "wrong-private-value",
                "csrf_token": csrf,
            },
        )
        login(client)

    assert "login_rejected" in caplog.text
    assert "login_success" in caplog.text
    for secret in (client.demo_key, "wrong-private-value", csrf):
        assert secret not in caplog.text


@pytest.mark.parametrize("csrf", ["", "wrong", "sai-mã"])
def test_invalid_token(client, csrf):
    client.get("/login", base_url=HTTPS)
    assert (
        client.post("/login", base_url=HTTPS, data={"csrf_token": csrf}).status_code
        == 403
    )


def test_invalid_credentials(client):
    data = {
        "student_id": "student01",
        "password": "<script>bad</script>",
        "csrf_token": token(client.get("/login", base_url=HTTPS)),
    }
    result = client.post("/login", base_url=HTTPS, data=data)
    assert result.status_code == 401
    assert b"<script>" not in result.data
    assert client.get("/timetable", base_url=HTTPS).location == "/login"


@pytest.mark.parametrize("path", ["/", "/login", "/timetable", "/logout"])
def test_http_closed_routes(client, path):
    assert client.get(path, base_url=HTTP).status_code == 404
    assert client.post(path, base_url=HTTP).status_code == 404


def sample_form(client):
    return {
        "student_id": "sample01",
        "password": client.application.config["SAMPLE_PASSWORD"],
    }


@pytest.mark.parametrize("base", [HTTP, HTTPS])
def test_fixture_only(client, base):
    form = client.get("/demo/login", base_url=base)
    assert form.status_code == 200
    assert f'name="password" value="{sample_form(client)["password"]}"' in form.text
    assert 'name="student_id" value="sample01" readonly' in form.text
    assert 'type="password"' in form.text and "readonly disabled" in form.text
    assert client.demo_key not in form.text and "student01" not in form.text
    assert client.get("/compare", base_url=base).location == "/demo/login"
    # The HTTP allowlist hides unmatched endpoints before Flask returns 405.
    assert client.post("/compare", base_url=base).status_code == (
        404 if base == HTTP else 405
    )


def test_stateless_http_sign_in(client):
    form = client.get("/demo/login", base_url=HTTP)
    assert "Set-Cookie" not in form.headers and "csrf_token" not in form.text
    page = client.post("/demo/login", base_url=HTTP, data=sample_form(client))
    assert page.status_code == 200
    assert b"Web Security" in page.data and b"No session created" in page.data
    assert "Set-Cookie" not in page.headers and b"avatar-menu" not in page.data
    assert client.get("/demo/timetable", base_url=HTTP).status_code == 404
    assert client.post("/demo/logout", base_url=HTTP).status_code == 404
    assert client.get("/demo/timetable", base_url=HTTPS).location == "/demo/login"


def enter_preview(client):
    data = sample_form(client)
    data["csrf_token"] = token(client.get("/demo/login", base_url=HTTPS))
    result = client.post("/demo/login", base_url=HTTPS, data=data)
    assert result.status_code == 303 and result.location == "/demo/timetable"
    assert "Secure" in result.headers["Set-Cookie"]
    return client.get("/demo/timetable", base_url=HTTPS)


def test_preview_session_isolation(client):
    assert (
        client.post("/demo/login", base_url=HTTPS, data=sample_form(client)).status_code
        == 403
    )
    page = enter_preview(client)
    assert "Demo session active" in page.text
    assert client.get("/demo/timetable", base_url=HTTPS).status_code == 200
    assert client.get("/timetable", base_url=HTTPS).location == "/login"
    assert client.post("/demo/logout", base_url=HTTPS).status_code == 403
    name = client.application.config["SESSION_COOKIE_NAME"]
    old = client.get_cookie(name).value
    result = client.post(
        "/demo/logout", base_url=HTTPS, data={"csrf_token": token(page)}
    )
    assert result.location == "/demo/login"
    client.set_cookie(name, old)
    assert client.get("/demo/timetable", base_url=HTTPS).location == "/demo/login"


def test_sample_never_grants_or_ends_private_access(client):
    data = sample_form(client)
    data["csrf_token"] = token(client.get("/login", base_url=HTTPS))
    assert client.post("/login", base_url=HTTPS, data=data).status_code == 401
    login(client)
    page = enter_preview(client)
    client.post("/demo/logout", base_url=HTTPS, data={"csrf_token": token(page)})
    assert client.get("/timetable", base_url=HTTPS).status_code == 200


@pytest.mark.parametrize("base", [HTTP, HTTPS])
@pytest.mark.parametrize(
    "change",
    [
        {"student_id": "student01"},
        {"student_id": ["sample01", "sample01"]},
        {"password": "not-a-sample"},
        {"extra": "unexpected"},
    ],
)
def test_invalid_demo_form(client, base, change):
    data = {**sample_form(client), **change}
    if base == HTTPS:
        data["csrf_token"] = token(client.get("/demo/login", base_url=base))
    result = client.post("/demo/login", base_url=base, data=data)
    assert result.status_code == 400
    assert b"Web Security" not in result.data
    assert client.get("/demo/timetable", base_url=HTTPS).location == "/demo/login"


def test_reject_oversize_and_wrong_host(client):
    assert (
        client.post(
            "/demo/login", base_url=HTTP, data={"password": "x" * 5000}
        ).status_code
        == 413
    )
    assert client.get("/login", base_url="https://example.invalid").status_code == 400


def test_invalid_config():
    with pytest.raises(RuntimeError):
        create_app("missing")


def test_logout_revokes_cookie(client):
    login(client)
    name = client.application.config["SESSION_COOKIE_NAME"]
    old = client.get_cookie(name).value
    csrf = token(client.get("/timetable", base_url=HTTPS))
    client.post("/logout", base_url=HTTPS, data={"csrf_token": csrf})
    client.set_cookie(name, old)
    assert client.get("/timetable", base_url=HTTPS).location == "/login"


def test_second_login_replaces_first(client):
    login(client)
    other = client.application.test_client()
    other.demo_key = client.demo_key
    login(other)
    assert client.get("/timetable", base_url=HTTPS).location == "/login"
    assert other.get("/timetable", base_url=HTTPS).status_code == 200


def test_portal_styles_and_fonts(client):
    page = client.get("/login", base_url=HTTPS).text
    styles = re.findall(r'<link rel="stylesheet" href="([^"]+)"', page)
    assert "/static/css/tokens.css" in styles
    fonts = set()
    for url in styles:
        style = client.get(url, base_url=HTTPS)
        assert style.status_code == 200 and style.mimetype == "text/css"
        fonts.update(re.findall(r'url\("(/static/fonts/[^"]+)"\)', style.text))
    assert len(fonts) == 6
    for font in fonts:
        assert client.get(font, base_url=HTTPS).data.startswith(b"wOF2")


def test_transport_badge_and_account_menu(client):
    http = client.get("/demo/login", base_url=HTTP).text
    assert "status-http" in http and "status-hardened" not in http
    assert "status-hardened" in client.get("/demo/login", base_url=HTTPS).text
    login(client)
    page = client.get("/timetable", base_url=HTTPS).text
    assert '<details class="avatar-menu">' in page
    assert 'action="/logout"' in page
