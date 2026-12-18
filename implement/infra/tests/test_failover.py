import time
from http.client import HTTPException
import pytest
from lab import URL, dc, login, request, section, snapshot, wait_ready

pytestmark = [pytest.mark.operations, pytest.mark.browser]


def wait_down(names, deadline):
    # Ignore earlier failures followed by recovery in this same test session.
    while time.monotonic() < deadline:
        logs = dc("logs", "lb")
        if all(logs.rfind(f"tls/{n} is DOWN") > logs.rfind(f"tls/{n} is UP") for n in names):
            return
        time.sleep(.2)
    pytest.fail(f"HAProxy did not remove {names} within the time limit")


@pytest.mark.parametrize("service,remaining", [
    ("nginx", "portal_b"), ("apache", "portal_a"),
    ("portal_a", "portal_b"), ("portal_b", "portal_a"),
])
def test_HA02_HA03_HA04_HA05_HA06_HA08(page, service, remaining):
    initial = login(page)
    receipt = page.locator("code").inner_text()
    try:
        dc("stop", "-t", "2", service)
        start = time.monotonic()
        wait_down(["a" if remaining == "portal_b" else "b"], start + 10)
        for _ in range(3):
            status, headers, _ = request()
            assert status == 200 and headers["X-Branch"] == remaining
            response = page.goto(URL + "/timetable", timeout=4000)
            assert response.status == 200 and response.headers["x-branch"] == remaining
            assert "SV001" in page.locator("header").inner_text()
            assert receipt == page.locator("code").inner_text()
        elapsed = time.monotonic() - start
        print(f"Login on {initial}, {service} stopped, {remaining}: {elapsed:.2f}s")
        assert elapsed <= 10
    finally:
        dc("start", service)
        wait_ready()


def test_HA07_db_unavailable(page):
    login(page)
    page.goto(URL + "/sections")
    before = snapshot()
    try:
        dc("stop", "db")
        wait_down(["a", "b"], time.monotonic() + 15)
        with pytest.raises((OSError, HTTPException)):
            request()
        with page.expect_request(URL + "/enrollments"):
            section(page, "IT303").get_by_role("button", name="Đăng ký", exact=True).click()
            page.locator("dialog[open]").get_by_text("Xác nhận đăng ký", exact=True).click()
        assert "Đăng ký thành công" not in page.locator("body").inner_text()
    finally:
        dc("start", "db")
        wait_ready()
    assert snapshot() == before
