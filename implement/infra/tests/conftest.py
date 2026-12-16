import base64
from contextlib import contextmanager
import os
import ssl
from http.client import HTTPSConnection, HTTPException
from urllib.parse import urlsplit
import pytest
from playwright.sync_api import sync_playwright
from lab import URL, CERT, dc, sql, wait_ready


@pytest.fixture(scope="session", autouse=True)
def lab():
    if not CERT.is_file():
        pytest.fail("Generate local certificates first using web/certs.sh")
    try:
        dc("up", "-d", "--build")
        wait_ready()
        sql("""CREATE SCHEMA qa_seed;
            CREATE TABLE qa_seed.student AS TABLE student;
            CREATE TABLE qa_seed.section AS TABLE section;
            CREATE TABLE qa_seed.enrollment AS TABLE enrollment;
            CREATE TABLE qa_seed.activity AS TABLE activity;
            CREATE TABLE qa_seed.totals AS TABLE registration_totals;""")
        yield
    finally:
        dc("down", "--volumes", "--rmi", "local", "--timeout", "3")


@pytest.fixture(autouse=True)
def seed(lab):
    # The snapshot exists only in this run's private volume.
    sql("""BEGIN;
        SELECT 1 FROM qa_seed.student;
        TRUNCATE app_session,auth_window,activity,enrollment,student,section,registration_totals;
        INSERT INTO student SELECT * FROM qa_seed.student;
        INSERT INTO section(id,course_code,title,term,time_slot,capacity,credits,opened)
          SELECT id,course_code,title,term,time_slot,capacity,credits,opened FROM qa_seed.section;
        INSERT INTO enrollment SELECT * FROM qa_seed.enrollment;
        INSERT INTO activity OVERRIDING SYSTEM VALUE SELECT * FROM qa_seed.activity;
        INSERT INTO registration_totals SELECT * FROM qa_seed.totals;
        COMMIT;""")


@pytest.fixture(scope="session")
def browser(lab):
    with sync_playwright() as pw:
        channel = os.getenv("QA_BROWSER", "chrome" if os.name == "nt" else "chromium")
        instance = pw.chromium.launch(channel=channel)
        yield instance
        instance.close()


def connect_lab(page):
    # Chromium may skip Playwright route callbacks on redirects. Use the same
    # verified transport for every hop, including browser-managed redirects.
    client = page.context.new_cdp_session(page)
    trust = ssl.create_default_context(cafile=str(CERT))

    def forward(event):
        request = event["request"]
        request_id = event["requestId"]
        url = urlsplit(request["url"])
        path = url.path + ("?" + url.query if url.query else "")
        connection = HTTPSConnection(
            "localhost",
            18443,
            timeout=5,
            source_address=("127.0.0.1", 0),
            context=trust,
        )
        try:
            connection.request(
                request["method"],
                path,
                body=request.get("postData", "").encode(),
                headers=request["headers"],
            )
            response = connection.getresponse()
            headers = [
                {"name": key, "value": value}
                for key, value in response.getheaders()
                if key.lower()
                not in {"connection", "transfer-encoding", "content-length"}
            ]
            client.send(
                "Fetch.fulfillRequest",
                {
                    "requestId": request_id,
                    "responseCode": response.status,
                    "responseHeaders": headers,
                    "body": base64.b64encode(response.read()).decode("ascii"),
                },
            )
        except ssl.SSLCertVerificationError:
            client.send(
                "Fetch.failRequest", {"requestId": request_id, "errorReason": "Failed"}
            )
            raise
        except (OSError, HTTPException):
            client.send(
                "Fetch.failRequest",
                {"requestId": request_id, "errorReason": "ConnectionFailed"},
            )
        finally:
            connection.close()

    client.on("Fetch.requestPaused", forward)
    client.send("Fetch.enable", LAB_PATTERN)
    return client


LAB_PATTERN = {"patterns": [{"urlPattern": URL + "/*"}]}


@pytest.fixture
def lab_transports():
    return {}


@pytest.fixture
def offline(lab_transports):
    @contextmanager
    def disconnect(page):
        # Allow the browser network stack itself to reject offline navigation.
        transport = lab_transports.get(page)
        page.context.set_offline(True)
        try:
            if transport:
                transport.send("Fetch.disable")
            yield
        finally:
            if transport:
                transport.send("Fetch.enable", LAB_PATTERN)
            page.context.set_offline(False)

    return disconnect


@pytest.fixture
def new_page(browser, lab_transports):
    contexts = []

    def create():
        context = browser.new_context()
        contexts.append(context)
        page = context.new_page()
        if os.getenv("QA_NATIVE_TLS") != "1":
            lab_transports[page] = connect_lab(page)
        page.set_default_timeout(6000)
        return page

    yield create
    for context in contexts:
        context.close()


@pytest.fixture
def page(new_page):
    return new_page()
