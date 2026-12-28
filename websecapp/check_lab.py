"""Explicit local integration checks. No remote targets or automatic scans."""

import argparse
import http.client
import re
import ssl
import subprocess
from pathlib import Path
from urllib.parse import urlencode

from credentials import RUNTIME
from lab import check_https

CERT = RUNTIME / "tls/server.crt"


def require(ok: bool, description: str) -> None:
    if not ok:
        raise RuntimeError(description)


def verify_identity(cert: Path) -> None:
    """Keep the connection address and SNI fixed for all three checks."""
    base = [
        "openssl",
        "s_client",
        "-connect",
        "127.0.0.1:1000",
        "-servername",
        "localhost",
        "-verify_return_error",
        "-brief",
        "-no-CApath",
        "-no-CAstore",
    ]
    trusted = ["-CAfile", str(cert)]
    dns = ["-verify_hostname", "localhost"]
    cases = [
        ("V1", ["-no-CAfile", *dns], "self-signed certificate"),
        ("V2", [*trusted, *dns, "-tls1_2"], "TLSv1.2"),
        ("V2", [*trusted, *dns, "-tls1_3"], "TLSv1.3"),
        ("V3", [*trusted, "-verify_ip", "127.0.0.1"], "IP address mismatch"),
    ]
    for name, options, expected in cases:
        result = subprocess.run(
            [*base, *options],
            check=False,
            input=b"",
            capture_output=True,
            timeout=10,
        )
        log = (result.stderr + result.stdout).decode(errors="replace")
        require(
            (result.returncode == 0) == (name == "V2") and expected in log,
            f"{name}: unexpected OpenSSL result, exit {result.returncode}",
        )
        suite = re.search(r"Ciphersuite: (\S+)", log)
        print(name, expected, suite[1] if suite else "")


def request(
    path: str, expected: int, *, data=None, cookie="", plain=False, headers=None
):
    """Do not follow redirects or send cookies over the comparison link."""
    if plain:
        client = http.client.HTTPConnection("127.0.0.1", 1001, timeout=5)
    else:
        client = http.client.HTTPSConnection(
            "localhost",
            1000,
            context=ssl.create_default_context(cafile=str(CERT)),
            timeout=5,
        )
    fields = {"Host": "localhost", **(headers or {})}
    if cookie and not plain:
        fields["Cookie"] = cookie
    body = None
    if data is not None:
        body = urlencode(data)
        fields["Content-Type"] = "application/x-www-form-urlencoded"
    try:
        client.request("GET" if body is None else "POST", path, body, fields)
        reply = client.getresponse()
        content = reply.read(65536)
        require(
            reply.status == expected, f"{path}: expected {expected}, got {reply.status}"
        )
        return content, reply.headers
    finally:
        client.close()


def csrf(content: bytes) -> str:
    match = re.search(rb'name="csrf_token" value="([^"]+)"', content)
    if not match:
        raise RuntimeError("Missing CSRF token")
    return match[1].decode()


def check_portal() -> None:
    request("/timetable", 302)
    request("/healthz", 404)
    request("/login", 421, headers={"Host": "example.invalid"})
    request("/static/portal.css", 200)
    form, headers = request("/login", 200, headers={"X-Lab-Profile": "baseline"})
    cookie = headers["Set-Cookie"] or ""
    for flag in ("Secure", "HttpOnly", "SameSite=Strict"):
        require(flag in cookie, f"Missing cookie attribute {flag}")
    credentials = {
        "csrf_token": csrf(form),
        "student_id": "student01",
        "password": (RUNTIME / "demo-key.txt").read_text(encoding="ascii"),
    }
    _, headers = request("/login", 303, cookie=cookie.split(";")[0], data=credentials)
    require(headers["Location"] == "/timetable", "Unexpected login redirect")
    signed = headers["Set-Cookie"].split(";")[0]
    page, _ = request("/timetable", 200, cookie=signed)
    require(b"Web Security" in page, "Missing timetable")
    request("/logout", 403, data={}, cookie=signed)
    _, headers = request("/logout", 303, data={"csrf_token": csrf(page)}, cookie=signed)
    require("Max-Age=0" in (headers["Set-Cookie"] or ""), "Cookie not cleared")
    request("/timetable", 302, cookie=signed)
    print("HTTPS login, schedule, logout and access checks passed")


def sample_fields(page: bytes) -> dict[str, str]:
    """Extract only the public, fixed demo fields."""
    fields = dict(re.findall(rb'name="(student_id|password)" value="([^"]+)"', page))
    require(fields.get(b"student_id") == b"sample01", "Missing sample ID")
    require(
        bool(re.fullmatch(rb"LAB-[A-F0-9]{8}", fields.get(b"password", b""))),
        "Missing synthetic sample",
    )
    return {name.decode(): value.decode() for name, value in fields.items()}


def check_https_demo() -> dict[str, str]:
    """Exercise the sample session separately from the protected portal."""
    form, headers = request("/demo/login", 200)
    fields = sample_fields(form)
    cookie = headers["Set-Cookie"].split(";")[0]
    _, headers = request(
        "/demo/login", 303, cookie=cookie, data={**fields, "csrf_token": csrf(form)}
    )
    require(headers["Location"] == "/demo/timetable", "Wrong sample redirect")
    signed = headers["Set-Cookie"].split(";")[0]
    page, _ = request("/demo/timetable", 200, cookie=signed)
    require(b"Demo session active" in page, "No HTTPS demo session")
    request("/timetable", 302, cookie=signed)
    request("/demo/logout", 303, data={"csrf_token": csrf(page)}, cookie=signed)
    request("/demo/timetable", 302, cookie=signed)
    print("HTTPS sample sign-in and logout passed")
    return fields


def check_http_demo(expected: dict[str, str]) -> None:
    """Never submit a private account, session or user-provided data to HTTP."""
    for path in (
        "/login",
        "/timetable",
        "/logout",
        "/",
        "/demo/timetable",
        "/demo/logout",
    ):
        request(path, 404, plain=True, headers={"X-Forwarded-Proto": "https"})
    form, headers = request("/demo/login", 200, plain=True)
    require(
        "Set-Cookie" not in headers and sample_fields(form) == expected,
        "Unexpected HTTP form",
    )
    page, headers = request("/demo/login", 200, plain=True, data=expected)
    require(
        b"No session created" in page and b"Web Security" in page, "Missing preview"
    )
    require("Set-Cookie" not in headers, "HTTP created a session")
    print("HTTP sample sign-in without session passed")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--compare", action="store_true")
    args = parser.parse_args()
    check_https(CERT)
    verify_identity(CERT)
    check_portal()
    sample = check_https_demo()
    if args.compare:
        check_http_demo(sample)
