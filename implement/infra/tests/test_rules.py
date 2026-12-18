"""Regression tests run only in the disposable Compose project."""

import json
from lab import dc, sql, login, URL, ROOT, request
import pytest


def test_registration_rules():
    dc(
        "exec",
        "-T",
        "-u",
        "portal",
        "portal_a",
        "python",
        "-c",
        """
from campus.domain import Slot, Status, registration_status
slot = Slot(2, 450, 570)
assert slot.overlaps(Slot(2, 569, 600))
assert not slot.overlaps(Slot(2, 570, 600))
assert not slot.overlaps(Slot(3, 450, 570))
assert registration_status(False, True, 1, False) is Status.LAST
assert registration_status(False, True, 10, False).eligible
assert not registration_status(False, True, 10, True).eligible
assert registration_status(True, False, 0, True) is Status.REGISTERED
assert registration_status(False, False, 1, False) is Status.CLOSED
assert registration_status(False, True, 0, False) is Status.FULL
""",
    )


def test_route_policy():
    dc(
        "exec",
        "-T",
        "-u",
        "portal",
        "portal_a",
        "python",
        "-c",
        """
from app import app
from campus.auth import can_access
assert not can_access(None, 'unclassified', 'student')
assert not can_access(None, 'unclassified', 'admin')
assert not can_access('admin', 'admin.management', 'student')
assert not can_access('student', 'student.enroll', 'admin')
assert not can_access('student', 'student.enroll', 'unknown')
for rule in app.url_map.iter_rules():
    if rule.endpoint not in {'static', 'ready', 'auth.login'}:
        assert any(can_access(rule.endpoint.partition('.')[0], rule.endpoint, role)
                   for role in ('admin', 'student')), rule
""",
    )


def test_input_boundaries():
    dc(
        "exec",
        "-T",
        "-u",
        "portal",
        "portal_a",
        "python",
        "-c",
        """
from app import app
from campus.validation import parse_slot, validate_email, parse_uuid, valid_password
from werkzeug.exceptions import HTTPException
assert valid_password('á'*36) and not valid_password('á'*37)
assert validate_email('sv+lab@example.edu') == 'sv+lab@example.edu'
assert parse_slot('2','07:00','17:30').end == 1050
for fn, args in [(parse_slot, ('2','09:00','09:00')), (parse_slot, ('7','09:60','11:00')),
                 (parse_slot, ('1','08:00','10:00')), (parse_uuid, ('-'*36,)),
                 (validate_email, ('a@b..com',)), (validate_email, ('a b@test.edu',))]:
    try:
        fn(*args)
    except HTTPException as exc:
        assert exc.code in {400,409}
    else:
        raise AssertionError(fn.__name__)
""",
    )


@pytest.mark.browser
def test_history_pages(page):
    sql("""INSERT INTO activity(actor,section_id,action,target,outcome)
        SELECT s.id,c.id,'Đăng ký','IT303','Đã hết chỗ'
        FROM student s CROSS JOIN section c CROSS JOIN generate_series(1,51)
        WHERE student_code='SV001' AND course_code='IT303'""")
    login(page)
    page.goto(URL + "/history")
    assert page.locator("tr[data-row]").count() == 50
    page.get_by_text("Trang sau", exact=True).click()
    assert page.locator("tr[data-row]").count() == 2
    assert page.goto(URL + "/history?p=0").status == 400


def test_upgrade_preserves_receipts():
    check = (ROOT / "database/verify.sql").read_text(encoding="utf8")
    before = sql(check)
    dc(
        "exec",
        "-T",
        "-u",
        "postgres",
        "db",
        "psql",
        "-X",
        "-d",
        "campus",
        "-f",
        "/config/upgrade.sql",
    )
    assert sql(check) == before
    assert (
        sql(
            "SELECT weekday,start_minute,end_minute FROM section WHERE course_code='IT101'"
        )
        == "2|450|570"
    )


def test_attempt_window():
    sql(
        "INSERT INTO auth_window SELECT id,now(),10 FROM student WHERE student_code='SV001'"
    )
    query = "SELECT allow_attempt(id) FROM student WHERE student_code='SV001'"
    assert sql(query) == "f"
    sql("UPDATE auth_window SET started=now()-interval '61 seconds'")
    assert sql(query) == "t"
    assert sql("SELECT attempts FROM auth_window") == "1"


def test_correlated_logs():
    import time

    def read_log(service, identifier):
        for _ in range(8):
            lines = dc("logs", "--no-log-prefix", "--tail", "100", service)
            for line in lines.splitlines():
                if identifier in line:
                    return json.loads(line)
            time.sleep(0.2)
        pytest.fail("Missing correlated record in " + service)

    seen = set()
    for _ in range(6):
        status, headers, _ = request()
        assert status == 200
        branch = headers["X-Branch"]
        if branch in seen:
            continue
        seen.add(branch)
        identifier = headers["X-Request-ID"]
        assert identifier
        proxy = {"portal_a": "nginx", "portal_b": "apache"}[branch]
        for service in [proxy, branch]:
            record = read_log(service, identifier)
            assert record["schema_version"] == 1
            assert record["request_id"] == identifier
            assert record["source"] in {proxy, "portal"}
            assert record["elapsed_ms"] >= 0 and record["status"] == 200
        if len(seen) == 2:
            break
    assert len(seen) == 2


@pytest.mark.browser
def test_account_limit_response(page):
    sql(
        "INSERT INTO auth_window SELECT id,now(),10 FROM student WHERE student_code='SV001'"
    )
    page.goto(URL + "/login")
    page.fill("[name=code]", "SV001")
    import secrets

    page.fill("[name=password]", secrets.token_urlsafe(15))
    with page.expect_response(URL + "/login") as attempt:
        page.locator("button").click()
    assert attempt.value.status == 429
    assert attempt.value.headers["retry-after"] == "60"
    assert sql("SELECT count(*) FROM app_session") == "0"


@pytest.mark.browser
def test_password_change_revokes_other_sessions(new_page):
    from lab import qa_credentials
    import secrets

    first, second = new_page(), new_page()
    login(first)
    login(second)
    first.goto(URL + "/profile")
    first.locator("main [data-open=password]").click()
    dialog = first.locator("#password")
    dialog.locator("[name=current]").fill(qa_credentials()["SV001"])
    fresh = secrets.token_urlsafe(17)
    for field in ("password", "confirm"):
        dialog.locator(f"[name={field}]").fill(fresh)
    dialog.locator("button:not([type=button])").click()
    first.wait_for_url(URL + "/profile?saved=1")
    second.goto(URL + "/profile")
    assert second.url == URL + "/login"
    assert sql("SELECT count(*) FROM app_session") == "1"
