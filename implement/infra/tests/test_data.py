import os
import subprocess
import sys
import pytest
from lab import qa_credentials, ROOT, dc, login, snapshot, sql, wait_ready


def test_DB01_DB02_DB04_last_seat():
    result = subprocess.check_output(
        [sys.executable, "infra/check.py", "--qa"],
        cwd=ROOT,
        encoding="utf8",
        timeout=40,
        env={
            **os.environ,
            **{f"QA_{code}": password for code, password in qa_credentials().items()},
        },
    )
    print(result)
    statuses = [
        line.split()[1]
        for line in result.splitlines()
        if line.startswith("/enrollments ")
    ]
    assert sorted(statuses[:2]) == ["200", "409"] and statuses[2:] == ["200"]
    receipt = result.split("OK ")[-1].strip()
    rows = [line for line in snapshot().splitlines() if "|IT303|" in line]
    assert len(rows) == 1 and rows[0].endswith(f"|{receipt}|1")
    assert (
        sql("""SELECT course_code FROM section c JOIN enrollment e ON c.id=e.section_id
                  GROUP BY c.id HAVING count(*)>capacity""") == ""
    )


@pytest.mark.operations
def test_DB03_persistence():
    before = snapshot()
    dc("restart", "db")
    wait_ready()
    assert snapshot() == before


@pytest.mark.operations
@pytest.mark.browser
def test_DB05_restore(page):
    login(page)
    before = snapshot()
    assert sql("SELECT count(*) FROM app_session") == "1"
    dc(
        "exec",
        "-T",
        "-u",
        "postgres",
        "db",
        "sh",
        "-ec",
        """
        pg_dump -Fc --exclude-schema=qa_seed --exclude-table-data=public.auth_window --exclude-table-data=public.app_session campus -f /tmp/qa.dump
        createdb qa_restore
        pg_restore --exit-on-error -d qa_restore /tmp/qa.dump
    """,
    )
    assert snapshot("qa_restore") == before == snapshot()
    assert sql("SELECT count(*) FROM app_session", "qa_restore") == "0"
    assert sql("SELECT count(*) FROM auth_window", "qa_restore") == "0"
    checksums = (ROOT / "database/verify.sql").read_text(encoding="utf8")
    assert sql(checksums) == sql(checksums, "qa_restore")
    counts = """SELECT course_code, count(receipt_id), capacity FROM section s
                LEFT JOIN enrollment e ON s.id=e.section_id GROUP BY s.id ORDER BY 1"""
    assert sql(counts) == sql(counts, "qa_restore")
