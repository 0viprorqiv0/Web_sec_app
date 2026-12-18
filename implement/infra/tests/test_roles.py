import secrets
import pytest
from playwright.sync_api import expect
from lab import URL, login, section, sql

pytestmark = pytest.mark.browser


@pytest.fixture
def admin(page):
    sql("""INSERT INTO student(student_code,full_name,role,password_hash)
        SELECT 'ADMIN','Quản trị viên','admin',password_hash FROM student WHERE student_code='SV001'
        ON CONFLICT DO NOTHING""")
    login(page, "ADMIN")
    return page


def test_views(admin, new_page, tmp_path):
    student = new_page()
    login(student)
    errors = []
    for page, paths in [
        (
            student,
            ["dashboard", "sections", "timetable", "history", "profile", "login"],
        ),
        (
            admin,
            [
                "admin",
                "admin/students",
                "admin/courses",
                "admin/registrations",
                "admin/logs",
                "admin/demo",
                "admin/course/"
                + sql("SELECT id FROM section WHERE course_code='IT303'"),
            ],
        ),
    ]:
        page.on("pageerror", lambda e: errors.append(str(e)))
        for path in paths:
            response = page.goto(URL + "/" + path)
            assert response.status == 200, path
            assert page.url == URL + "/" + path
            for width in (1440, 360):
                page.set_viewport_size({"width": width, "height": 900})
                page.evaluate("document.fonts.ready")
                assert page.evaluate(
                    "document.documentElement.scrollWidth<=innerWidth"
                ), path
                page.screenshot(path=tmp_path / f"{path.replace('/','-')}-{width}.jpg")
    print(tmp_path)
    assert not errors


def test_course_edit_and_student_creation(admin):
    admin.goto(URL + "/admin/courses")
    row = admin.locator("tr").filter(has_text="IT303")
    row.get_by_text("Chỉnh sửa", exact=True).click()
    dialog = admin.locator("dialog[open]")
    dialog.locator("[name=capacity]").fill("2")
    dialog.get_by_text("Lưu thay đổi").click()
    expect(row).to_contain_text("0/2")
    row.get_by_text("Chỉnh sửa", exact=True).click()
    dialog.locator("[name=capacity]").fill("1")
    dialog.get_by_text("Lưu thay đổi").click()
    expect(row).to_contain_text("0/1")
    admin.goto(URL + "/admin/students")
    admin.get_by_text("+ Thêm sinh viên").click()
    for field, value in {
        "name": "Sinh viên thử",
        "code": "SV900",
        "email": "sv900@example.edu",
        "class": "LAB",
        "major": "CNTT",
        "password": secrets.token_urlsafe(16),
    }.items():
        dialog.locator(f"[name={field}]").fill(value)
    dialog.get_by_text("Lưu thay đổi").click()
    expect(admin.locator("tbody")).to_contain_text("SV900")


def test_history_cancel_and_demo(admin, new_page):
    page = new_page()
    login(page)
    for attempt in range(2):
        page.goto(URL + "/sections")
        section(page, "IT303").get_by_role("button", name="Đăng ký", exact=True).click()
        page.locator("dialog[open]").get_by_text("Xác nhận đăng ký", exact=True).click()
        expect(page.locator("h1")).to_have_text("Đăng ký thành công")
        if not attempt:
            page.goto(URL + "/sections")
            section(page, "IT303").get_by_text("Hủy đăng ký", exact=True).click()
            page.locator("dialog[open]").get_by_text("Xác nhận hủy", exact=True).click()
            page.goto(URL + "/history")
            expect(page.locator("tbody")).to_contain_text("Đã hủy")
    admin.goto(URL + "/admin/demo")
    admin.get_by_text("Đặt lại IT303", exact=True).first.click()
    dialog = admin.locator("dialog[open]")
    dialog.locator("input[name=confirm]").fill("IT303")
    dialog.get_by_text("Xác nhận", exact=True).click()
    expect(admin.locator("main")).to_contain_text("Còn 1 chỗ")
    assert sql("SELECT count(*) FROM enrollment") == "2"


def test_live_registration(admin, new_page):
    admin.goto(URL + "/admin/registrations")
    admin.fill("input[type=search]", "SV001")
    admin.locator("h1").click()
    student = new_page()
    login(student)
    student.goto(URL + "/sections")
    expect(section(student, "IT306")).to_contain_text("Trùng lịch")
    section(student, "IT303").get_by_role("button", name="Đăng ký", exact=True).click()
    student.locator("dialog[open]").get_by_text("Xác nhận đăng ký", exact=True).click()
    receipt = student.locator("code").inner_text()
    admin.bring_to_front()
    row = admin.locator("tbody tr").first
    expect(row.locator("dialog code")).to_have_text(receipt, timeout=9000)
    expect(row).to_contain_text("IT303", timeout=9000)
    expect(admin.locator("input[type=search]")).to_have_value("SV001")
    row.get_by_role("button", name="Chi tiết").click()
    expect(admin.locator("dialog[open]")).to_contain_text(receipt)


def test_restore_and_role_navigation(admin, new_page):
    student = new_page()
    login(student)
    assert student.goto(URL + "/admin").status == 403
    assert admin.goto(URL + "/dashboard").status == 403
    admin.goto(URL + "/admin/demo")
    admin.locator('[data-open="restore"]').click()
    dialog = admin.locator("dialog[open]")
    dialog.locator("input[name=confirm]").fill("IT303")
    dialog.get_by_text("Xác nhận", exact=True).click()
    expect(admin.locator(".notice")).to_have_text("Đã lưu thay đổi.")
    assert sql("SELECT count(*) FROM enrollment") == "2"
