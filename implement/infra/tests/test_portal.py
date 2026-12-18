import secrets
from uuid import UUID

import pytest
from playwright.sync_api import Error, expect

from lab import URL, login, section, snapshot, sql

pytestmark = pytest.mark.browser


def test_F01_F08_personal_schedule(new_page):
    for student, course in [("SV001", "IT101"), ("SV002", "IT205")]:
        page = new_page()
        login(page, student)
        assert page.locator("article small").all_text_contents() == [course]
        assert f"{student}|{course}|{page.locator('code').inner_text()}|" in snapshot()


def test_F02_login_message(page):
    page.goto(URL + "/login")
    page.fill("[name=code]", "SV001")
    page.fill("[name=password]", secrets.token_urlsafe(16))
    with page.expect_response(URL + "/login") as result:
        page.locator("button").click()
    assert result.value.status == 401
    expect(page.get_by_role("alert")).to_have_text(
        "Mã sinh viên hoặc mật khẩu chưa đúng."
    )


def test_F03_UI05_add_course(page):
    login(page)
    page.goto(URL + "/sections")
    course = section(page, "IT205")
    expect(course).to_contain_text("Còn 24 chỗ")
    course.get_by_role("button", name="Đăng ký", exact=True).click()
    page.locator("dialog[open]").get_by_text("Xác nhận đăng ký", exact=True).click()
    receipt = str(UUID(page.locator("code").inner_text()))
    page.goto(URL + "/timetable")
    assert page.locator("article small").all_text_contents() == ["IT101", "IT205"]
    expect(section(page, "IT205")).to_contain_text("Thứ 4 · 13:30 – 15:30")
    expect(section(page, "IT205").locator("code")).to_have_text(receipt)
    assert f"SV001|IT205|{receipt}|25" in snapshot()
    assert sql("SELECT count(*) FROM enrollment") == "3"
    assert (
        sql("""SELECT capacity-count(*) FROM section c JOIN enrollment e
               ON c.id=e.section_id WHERE course_code='IT205' GROUP BY capacity""")
        == "23"
    )


def test_F05_existing_receipt(page):
    login(page)
    before = snapshot()
    receipt = page.locator("code").inner_text()
    page.goto(URL + "/sections")
    for _ in range(2):
        page.reload()
        row = section(page, "IT101")
        expect(row.get_by_text("Biên nhận")).to_have_attribute(
            "href", "/receipts/" + receipt
        )
        assert row.get_by_role("button", name="Đăng ký", exact=True).count() == 0
    assert snapshot() == before


def test_F06_logout(page):
    login(page)
    page.locator(".account summary").click()
    page.get_by_text("Đăng xuất").click()
    expect(page).to_have_url(URL + "/login")
    page.goto(URL + "/timetable")
    expect(page).to_have_url(URL + "/login")
    assert sql("SELECT count(*) FROM app_session") == "0"


def test_F07_expiration(page):
    login(page)
    assert (
        sql(
            """SELECT expires_at-now() BETWEEN interval '29 minutes' AND interval '30 minutes'
                  FROM app_session"""
        )
        == "t"
    )
    sql("UPDATE app_session SET expires_at=now()+interval '1 minute'")
    page.reload()
    expect(page).to_have_url(URL + "/timetable")
    assert sql("SELECT expires_at < now()+interval '2 minutes' FROM app_session") == "t"
    sql("UPDATE app_session SET expires_at=now()-interval '1 minute'")
    page.reload()
    expect(page).to_have_url(URL + "/login")


@pytest.mark.parametrize("width", [360, 768, 1440])
def test_UI01_layout(page, width):
    page.set_viewport_size({"width": width, "height": 820})
    for path in ["/login", "/timetable", "/sections"]:
        if path == "/timetable":
            login(page)
        else:
            page.goto(URL + path)
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth"), path
        assert page.locator("article code,button,nav a").evaluate_all(
            "els => els.every(e => e.getBoundingClientRect().right <= innerWidth && e.clientWidth >= e.scrollWidth)"
        ), path


def test_F04_UI02_UI03_last_seat(new_page):
    a, b = new_page(), new_page()
    for page, student in [(a, "SV001"), (b, "SV002")]:
        login(page, student)
        page.goto(URL + "/sections")
        expect(section(page, "IT303")).to_contain_text("Còn 1 chỗ")
    for page, status in [(a, 200), (b, 409)]:
        with page.expect_response(URL + "/enrollments") as response:
            section(page, "IT303").get_by_role(
                "button", name="Đăng ký", exact=True
            ).click()
            page.locator("dialog[open]").get_by_text(
                "Xác nhận đăng ký", exact=True
            ).click()
        assert response.value.status == status
    expect(a.locator("h1")).to_have_text("Đăng ký thành công")
    receipt = a.locator("code").inner_text()
    a.get_by_text("Xem thời khóa biểu", exact=False).click()
    expect(section(a, "IT303")).to_contain_text(receipt)
    expect(b.locator("h1")).to_have_text("Lớp đã đầy")
    b.get_by_text("Chọn lớp khác").click()
    expect(section(b, "IT303")).to_contain_text("Đã hết chỗ")
    expect(
        section(b, "IT303").get_by_role("button", name="Đăng ký", exact=True)
    ).to_have_count(0)
    expect(section(b, "IT205").get_by_text("Biên nhận")).to_be_visible()
    expect(
        section(b, "IT101").get_by_role("button", name="Đăng ký", exact=True)
    ).to_be_visible()
    b.goto(URL + "/timetable")
    expect(section(b, "IT303")).to_have_count(0)


def test_UI04_offline(page, offline):
    login(page)
    before = snapshot()
    with offline(page):
        with pytest.raises(Error, match="INTERNET_DISCONNECTED|ERR_FAILED"):
            page.goto(URL + "/sections")
    page.goto(URL + "/sections")
    expect(page.locator("article")).to_have_count(8)
    assert before == snapshot()


@pytest.mark.parametrize("width", [1440, 360])
def test_calendar_week_and_details(page, width):
    page.set_viewport_size({"width": width, "height": 900})
    login(page)
    page.goto(URL + "/timetable")
    initial_week = page.locator("#period").inner_text()
    page.locator("#pick").fill("2026-12-31")
    expect(page.locator("#period")).to_have_text("28/12/2026 – 02/01/2027")
    page.locator("#next").click()
    expect(page.locator("#period")).to_have_text("04/01/2027 – 09/01/2027")
    page.locator("#previous").click()
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
    if width == 1440:
        page.locator(".week .block").first.click()
    else:
        page.get_by_text("Chi tiết buổi học").first.click()
    dialog = page.locator("dialog[open]")
    for value in ("IT101", "28/12/2026", "07:30 – 09:30", "120 phút", "3 tín chỉ"):
        expect(dialog).to_contain_text(value)
    dialog.get_by_text("Đóng").click()
    page.locator("#current").click()
    expect(page.locator("#period")).to_have_text(initial_week)
