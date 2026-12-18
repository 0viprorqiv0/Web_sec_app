"""Temporarily stop the web server that served login in the local lab."""

import subprocess
import time
from pathlib import Path
from check import call, student_password


def compose(*args):
    subprocess.run(
        ["docker", "compose", *args], check=True, cwd=Path(__file__).resolve().parent
    )


response, _ = call(
    "/login", data={"code": "SV001", "password": student_password("SV001")}
)
assert response.status == 303
cookie = response.getheader("Set-Cookie").split(";")[0]
branch = response.getheader("X-Branch")
server = {"portal_a": "nginx", "portal_b": "apache"}[branch]
try:
    compose("stop", server)
    start = time.monotonic()
    consecutive = 0
    while time.monotonic() - start < 10:
        try:
            r, body = call("/timetable", cookie)
            assert (
                r.status == 200
                and r.getheader("X-Branch") != branch
                and "SV001" in body
            )
            consecutive += 1
            if consecutive == 3:
                break
        except OSError:
            consecutive = 0
        time.sleep(0.2)
    elapsed = time.monotonic() - start
    assert consecutive == 3 and elapsed <= 10
    print(f"Three consecutive successes after {elapsed:.2f}s")
finally:
    compose("start", server)
