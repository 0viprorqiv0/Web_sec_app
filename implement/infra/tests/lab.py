import os
import ssl
import subprocess
import time
import uuid
from http.client import HTTPSConnection, HTTPConnection, HTTPException
from pathlib import Path
from urllib.parse import urlencode

ROOT = Path(__file__).resolve().parents[2]
PROJECT = "campusqa" + uuid.uuid4().hex[:12]
URL = "https://localhost:18443"
CERT = ROOT / "secrets/web/cert.pem"
BRANCHES = {"portal_a", "portal_b"}


def dc(*args, mode="portal"):
    cmd = [
        "docker",
        "compose",
        "-p",
        PROJECT,
        "-f",
        "infra/compose.yaml",
        "-f",
        "infra/tests/compose.test.yaml",
        *args,
    ]
    return subprocess.check_output(
        cmd, cwd=ROOT, env={**os.environ, "MODE": mode}, encoding="utf8", timeout=240
    ).strip()


def sql(statement, database="campus"):
    return dc(
        "exec",
        "-T",
        "-u",
        "postgres",
        "db",
        "psql",
        "-XAt",
        "-v",
        "ON_ERROR_STOP=1",
        "-d",
        database,
        "-c",
        statement,
    )


def request(
    path="/login",
    *,
    plain=False,
    data=None,
    method="GET",
    host="localhost",
    context=None,
):
    if plain:
        client = HTTPConnection(host, 18080, timeout=2, source_address=("127.0.0.1", 0))
    else:
        client = HTTPSConnection(
            host,
            18443,
            timeout=2,
            source_address=("127.0.0.1", 0),
            context=context or ssl.create_default_context(cafile=str(CERT)),
        )
    try:
        client.request(
            "POST" if data else method,
            path,
            urlencode(data or {}),
            {"Content-Type": "application/x-www-form-urlencoded"},
        )
        response = client.getresponse()
        return response.status, response.headers, response.read().decode()
    finally:
        client.close()


def wait_ready(branches=BRANCHES, timeout=40):
    deadline = time.monotonic() + timeout
    seen = set()
    while time.monotonic() < deadline:
        try:
            status, headers, body = request()
            if status == 200 and "Đăng nhập" in body:
                seen.add(headers["X-Branch"])
                if branches <= seen:
                    return
        except (OSError, HTTPException):
            pass
        time.sleep(0.25)
    raise AssertionError(f"Expected {branches}, got {seen}")


def qa_credentials():
    # Read only the disposable DB's randomly generated fixture, never the main project.
    rows = dc(
        "exec",
        "-T",
        "-u",
        "postgres",
        "db",
        "cat",
        "/var/lib/postgresql/students.local",
    )
    return dict(line.split() for line in rows.splitlines())


def login(page, student="SV001"):
    page.goto(URL + "/login")
    page.fill("[name=code]", student)
    page.fill(
        "[name=password]", qa_credentials()["SV001" if student == "ADMIN" else student]
    )
    with page.expect_response(
        lambda r: r.url == URL + "/login" and r.request.method == "POST"
    ) as result:
        page.locator("button").click()
    assert result.value.status == 303
    page.wait_for_url(URL + ("/admin" if student == "ADMIN" else "/dashboard"))
    if student != "ADMIN":
        page.goto(URL + "/timetable")
        if page.locator("#switch").is_visible():
            page.locator("#switch").click()
    assert student in page.locator("header").text_content()
    return result.value.headers["x-branch"]


def section(page, course):
    return page.locator("article").filter(has_text=course)


def snapshot(database="campus"):
    return sql(
        """SELECT student_code,course_code,receipt_id,capacity
                  FROM enrollment e JOIN student s ON e.student_id=s.id
                  JOIN section c ON e.section_id=c.id ORDER BY 1,2""",
        database,
    )
