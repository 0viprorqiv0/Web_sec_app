"""Run once on a freshly seeded lab. Consumes the last IT303 seat."""

from getpass import getpass
import os
import http.client
import re
import ssl
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from urllib.parse import urlencode

PORT = 18443 if __name__ == "__main__" and sys.argv[1:] == ["--qa"] else 443
ORIGIN = "https://localhost" if PORT == 443 else f"https://localhost:{PORT}"
context = ssl.create_default_context(
    cafile=str(Path(__file__).resolve().parents[1] / "secrets/web/cert.pem")
)


def call(path, cookie="", data=None):
    client = http.client.HTTPSConnection(
        "localhost", PORT, context=context, timeout=5, source_address=("127.0.0.1", 0)
    )
    headers = {
        "Origin": ORIGIN,
        "Cookie": cookie,
        "Content-Type": "application/x-www-form-urlencoded",
    }
    client.request("POST" if data else "GET", path, urlencode(data or {}), headers)
    response = client.getresponse()
    body = response.read().decode()
    client.close()
    print(path, response.status, response.getheader("X-Branch"))
    return response, body


def student_password(code):
    if PORT == 18443:
        return os.environ[f"QA_{code}"]
    return getpass(f"{code} password: ")


def login(code):
    response, _ = call(
        "/login", data={"code": code, "password": student_password(code)}
    )
    assert response.status == 303
    cookie = response.getheader("Set-Cookie").split(";")[0]
    resp, page = call("/timetable", cookie)
    assert resp.status == 200 and code in page
    assert {resp.getheader("X-Branch"), response.getheader("X-Branch")} == {
        "portal_a",
        "portal_b",
    }
    _, page = call("/sections", cookie)
    csrf = re.search('name="csrf" value="([^"]+)"', page)[1]
    section = re.search('IT303.*?name="section" value="([^"]+)"', page, re.S)
    assert section, "IT303 must have one seat left"
    return cookie, {"csrf": csrf, "section": section[1]}


if __name__ == "__main__":
    users = [login(code) for code in ("SV001", "SV002")]
    with ThreadPoolExecutor(2) as pool:
        results = list(pool.map(lambda args: call("/enrollments", *args), users))
    statuses = [r.status for r, _ in results]
    assert sorted(statuses) == [200, 409]
    winner = statuses.index(200)
    receipt = re.search("<code>(.*?)</code>", results[winner][1])[1]
    assert receipt in call("/enrollments", *users[winner])[1]
    assert receipt in call("/timetable", users[winner][0])[1]
    for cookie, data in users:
        assert call("/logout", cookie, {"csrf": data["csrf"]})[0].status == 303
        assert call("/timetable", cookie)[0].status == 303
    print("OK", receipt)
