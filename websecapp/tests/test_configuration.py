"""Offline configuration and local credential checks."""

import hashlib
import shutil
import ssl
import subprocess
from unittest.mock import patch

import pytest
import yaml

import credentials
import lab


def create_bundle(directory, openssl):
    tls = directory / "tls"
    tls.mkdir(parents=True)
    cert = tls / "server.crt"
    key = tls / "server.key"
    subprocess.run(
        [
            openssl,
            "req",
            "-x509",
            "-newkey",
            "rsa:2048",
            "-noenc",
            "-sha256",
            "-days",
            "1",
            "-subj",
            "/CN=localhost",
            "-addext",
            "subjectAltName=DNS:localhost",
            "-addext",
            "basicConstraints=critical,CA:FALSE",
            "-addext",
            "extendedKeyUsage=serverAuth",
            "-keyout",
            str(key),
            "-out",
            str(cert),
        ],
        check=True,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.PIPE,
        timeout=30,
    )
    demo_key = b"A" * 32
    (directory / "demo-key.txt").write_bytes(demo_key)
    digest = hashlib.sha256(demo_key).hexdigest()
    (directory / "portal.env").write_text(f"DEMO_KEY_SHA256={digest}\n")
    for path in (cert, key, directory / "demo-key.txt", directory / "portal.env"):
        path.chmod(0o600)
    return cert, key


@pytest.fixture()
def generated_bundle(tmp_path):
    openssl = shutil.which("openssl")
    if openssl is None:
        pytest.skip("OpenSSL CLI is required for generated certificate fixtures")
    bundle = tmp_path / "bundle"
    cert, key = create_bundle(bundle, openssl)
    return openssl, bundle, cert, key


def test_isolation_and_ports():
    base = yaml.safe_load((lab.ROOT / "compose.yaml").read_text())
    extra = yaml.safe_load((lab.ROOT / "compose.compare.yaml").read_text())
    assert set(base["services"]) == {"portal", "nginx"}
    portal = base["services"]["portal"]
    assert "ports" not in portal and portal["networks"] == ["backend"]
    assert base["networks"]["backend"]["internal"]
    assert base["services"]["nginx"]["ports"] == ["127.0.0.1:1000:443"]
    assert extra["services"]["nginx"]["ports"] == ["127.0.0.1:1001:80"]
    assert all(v.endswith(":ro") for v in base["services"]["nginx"]["volumes"])


def test_compose_applies_container_boundaries_and_resource_limits():
    compose = yaml.safe_load((lab.ROOT / "compose.yaml").read_text())
    portal = compose["services"]["portal"]
    nginx = compose["services"]["nginx"]

    assert portal["read_only"] is True
    assert "/tmp:size=16m,noexec,nosuid" in portal["tmpfs"]
    assert portal["cap_drop"] == ["ALL"]
    assert "no-new-privileges:true" in portal["security_opt"]
    assert portal["healthcheck"]["timeout"] == "3s"
    assert portal["healthcheck"]["retries"] == 10
    assert "no-new-privileges:true" in nginx["security_opt"]


def test_nginx_restricts_protocols_and_request_resources():
    config = (lab.ROOT / "nginx" / "portal.conf").read_text()

    for directive in (
        "client_max_body_size 4k;",
        "client_body_timeout 10s;",
        "proxy_read_timeout 10s;",
        "ssl_protocols TLSv1.2 TLSv1.3;",
        "ssl_ciphers ECDHE-RSA-AES128-GCM-SHA256:ECDHE-RSA-AES256-GCM-SHA384;",
        "ssl_early_data off;",
        "ssl_session_tickets off;",
        "access_log off;",
        "server_tokens off;",
    ):
        assert directive in config
    assert "proxy_set_header Cookie $portal_cookie;" in config
    assert "proxy_hide_header Set-Cookie;" in config


def test_start_does_not_publish_http_by_default():
    with patch("lab.subprocess.run") as run:
        lab.compose("config", "--quiet")
        assert "compose.compare.yaml" not in run.call_args.args[0]
        lab.compose("config", "--quiet", compare=True)
        assert "compose.compare.yaml" in run.call_args.args[0]
        run.side_effect = subprocess.CalledProcessError(1, ["docker"])
        with pytest.raises(subprocess.CalledProcessError):
            lab.compose("up")


def test_interrupted_setup_is_never_overwritten(tmp_path):
    bundle = tmp_path / "bundle"
    bundle.mkdir()
    (bundle / "tls").mkdir()
    original = bundle / "tls" / "server.key"
    original.write_bytes(b"fixture")
    with pytest.raises(ValueError):
        credentials.prepare(bundle)
    assert original.read_bytes() == b"fixture"


def test_http_readiness_requires_sample_form_without_session(tmp_path):
    with patch("lab.http.client.HTTPConnection") as connection:
        client = connection.return_value
        response = client.getresponse.return_value
        response.status = 200
        response.headers = {}
        response.read.return_value = b'<form action="/demo/login">'
        lab.check_demo(tmp_path / "server.crt", plain=True)
        client.request.assert_called_once_with(
            "GET", "/demo/login", headers={"Host": "localhost"}
        )
        response.headers = {"Set-Cookie": "fixture"}
        with pytest.raises(ValueError, match="Unexpected session"):
            lab.check_demo(tmp_path / "server.crt", plain=True)
        response.headers = {}
        response.read.return_value = b"placeholder"
        with pytest.raises(ValueError, match="unavailable"):
            lab.check_demo(tmp_path / "server.crt", plain=True)
        assert client.close.call_count == 3


def test_tampered_demo_key(tmp_path):
    (tmp_path / "tls").mkdir()
    for name in ["tls/server.crt", "tls/server.key", "portal.env", "demo-key.txt"]:
        path = tmp_path / name
        path.write_bytes(b"x" * 32)
        path.chmod(0o600)
    with pytest.raises(ValueError, match="Invalid demo credentials"):
        credentials.prepare(tmp_path)


def test_reuse_existing_bundle(tmp_path):
    (tmp_path / "tls").mkdir()
    for name in ["tls/server.crt", "tls/server.key", "demo-key.txt", "portal.env"]:
        path = tmp_path / name
        path.write_bytes(b"x" * 32)
        path.chmod(0o600)
    digest = hashlib.sha256(b"x" * 32).hexdigest()
    (tmp_path / "portal.env").write_text(f"DEMO_KEY_SHA256={digest}\n")
    with (
        patch("credentials.ssl.SSLContext"),
        patch("credentials.subprocess.run") as run,
        patch(
            "credentials.subprocess.check_output", return_value="DNS:localhost"
        ) as san,
    ):
        assert credentials.prepare(tmp_path) == tmp_path / "tls/server.crt"
        assert run.call_args.args[0][1] == "verify"
        san.return_value = "DNS:localhost, IP Address:127.0.0.1"
        with pytest.raises(ValueError, match="localhost"):
            credentials.prepare(tmp_path)


def test_certificate_and_private_key_must_match(generated_bundle, tmp_path):
    openssl, bundle, cert, key = generated_bundle
    other_cert, other_key = create_bundle(tmp_path / "other", openssl)
    original = cert.read_bytes()
    key.write_bytes(other_key.read_bytes())
    key.chmod(0o600)

    with pytest.raises(ssl.SSLError):
        credentials.prepare(bundle)

    assert cert.read_bytes() == original
    assert other_cert.exists()


def test_certificate_validation_rejects_not_yet_valid_and_expired_times(
    generated_bundle,
):
    openssl, _, cert, _ = generated_bundle
    dates = subprocess.check_output(
        [openssl, "x509", "-in", str(cert), "-noout", "-startdate", "-enddate"],
        text=True,
        timeout=10,
    ).splitlines()
    not_before = ssl.cert_time_to_seconds(dates[0].split("=", 1)[1])
    not_after = ssl.cert_time_to_seconds(dates[1].split("=", 1)[1])

    for timestamp, expected in (
        (not_before - 1, "not yet valid"),
        (not_after + 1, "expired"),
    ):
        result = subprocess.run(
            [
                openssl,
                "verify",
                "-check_ss_sig",
                "-purpose",
                "sslserver",
                "-verify_hostname",
                "localhost",
                "-trusted",
                str(cert),
                "-attime",
                str(timestamp),
                str(cert),
            ],
            check=False,
            capture_output=True,
            text=True,
            timeout=10,
        )
        assert result.returncode != 0
        assert expected in result.stdout + result.stderr


def test_self_signed_certificate_requires_explicit_trust(generated_bundle):
    openssl, _, cert, _ = generated_bundle
    untrusted = subprocess.run(
        [openssl, "verify", "-verify_hostname", "localhost", str(cert)],
        check=False,
        capture_output=True,
        text=True,
        timeout=10,
    )
    trusted = subprocess.run(
        [
            openssl,
            "verify",
            "-verify_hostname",
            "localhost",
            "-trusted",
            str(cert),
            str(cert),
        ],
        check=False,
        capture_output=True,
        text=True,
        timeout=10,
    )

    assert untrusted.returncode != 0
    assert trusted.returncode == 0


def test_reusing_generated_certificate_preserves_its_fingerprint(generated_bundle):
    _, bundle, cert, _ = generated_bundle
    original = hashlib.sha256(
        ssl.PEM_cert_to_DER_cert(cert.read_text(encoding="ascii"))
    ).digest()

    assert credentials.prepare(bundle) == cert

    current = hashlib.sha256(
        ssl.PEM_cert_to_DER_cert(cert.read_text(encoding="ascii"))
    ).digest()
    assert current == original


def test_https_check_rejects_a_different_served_certificate(generated_bundle):
    _, _, cert, _ = generated_bundle
    with patch("lab.http.client.HTTPSConnection") as connection:
        client = connection.return_value
        client.sock.getpeercert.return_value = b"different certificate bytes"

        with pytest.raises(ValueError, match="differs from the local certificate"):
            lab.check_https(cert)
