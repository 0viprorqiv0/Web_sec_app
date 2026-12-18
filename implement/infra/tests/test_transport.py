import ssl
import time
from http.client import HTTPException
import pytest
from lab import BRANCHES, CERT, dc, request, snapshot, sql, wait_ready


@pytest.mark.parametrize("method", ["GET", "HEAD"])
def test_TLS01_redirect(method):
    status, headers, _ = request(plain=True, method=method)
    assert status == 308
    assert headers["Location"] == "https://localhost/login"


def test_TLS02_untrusted():
    with pytest.raises(ssl.SSLCertVerificationError) as err:
        request(context=ssl.SSLContext(ssl.PROTOCOL_TLS_CLIENT))
    assert err.value.verify_code == 18


def test_TLS03_trusted():
    status, _, body = request()
    assert status == 200 and "Đăng nhập" in body


def test_TLS04_ip_mismatch():
    with pytest.raises(ssl.SSLCertVerificationError) as err:
        request(host="127.0.0.1")
    assert err.value.verify_code == 64


def test_HA01_TLS06_TLS07_both_branches():
    from http.client import HTTPSConnection
    context = ssl.create_default_context(cafile=str(CERT))
    expected = ssl.PEM_cert_to_DER_cert(CERT.read_text())
    branches = set()
    for _ in range(4):
        client = HTTPSConnection("localhost", 18443, context=context, timeout=4, source_address=("127.0.0.1", 0))
        try:
            client.connect()
            assert client.sock.getpeercert(binary_form=True) == expected
            version, cipher = client.sock.version(), client.sock.cipher()[0]
            assert version in ("TLSv1.2", "TLSv1.3") and cipher
            client.request("GET", "/login")
            response = client.getresponse()
            assert response.status == 200
            branch = response.getheader("X-Branch")
            print(branch, version, cipher)
            branches.add(branch)
        finally:
            client.close()
    assert branches == BRANCHES


def test_TLS08_database_clients():
    rows = sql("""SELECT DISTINCT usename,ssl,client_dn FROM pg_stat_ssl
                  JOIN pg_stat_activity USING(pid) WHERE usename IN ('portal_a','portal_b')""")
    assert set(rows.splitlines()) == {f"{name}|t|/CN={name}" for name in BRANCHES}


@pytest.mark.operations
def test_TLS05_demo():
    before = snapshot()
    try:
        dc("up", "-d", mode="demo")
        deadline = time.monotonic() + 30
        while time.monotonic() < deadline:
            try:
                if "SV-DEMO" in request()[2]:
                    break
            except (OSError, HTTPException):
                pass
            time.sleep(.3)
        else:
            pytest.fail("Demo did not start")
        for plain in (True, False):
            status, headers, body = request(plain=plain, data={"sample": "SV-DEMO"})
            assert status == 200 and "Đã nhận SV-DEMO" in body
            assert headers["X-Branch"] == "portal_a" and "Set-Cookie" not in headers
        assert snapshot() == before
        assert sql("SELECT count(*) FROM app_session") == "0"
    finally:
        dc("up", "-d")
        wait_ready()
