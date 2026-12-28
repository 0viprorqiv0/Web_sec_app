"""Prepare and validate local lab credentials without exposing secrets."""

import hashlib
import os
import re
import secrets
import ssl
import subprocess
from pathlib import Path

RUNTIME = Path(__file__).resolve().parent / ".runtime"


def _generate(directory: Path) -> None:
    directory.mkdir(mode=0o700)
    tls = directory / "tls"
    tls.mkdir(mode=0o700)
    subprocess.run(
        [
            "openssl",
            "req",
            "-x509",
            "-newkey",
            "rsa:3072",
            "-noenc",
            "-sha256",
            "-days",
            "30",
            "-subj",
            "/CN=localhost",
            "-addext",
            "subjectAltName=DNS:localhost",
            "-addext",
            "basicConstraints=critical,CA:FALSE",
            "-addext",
            "extendedKeyUsage=serverAuth",
            "-keyout",
            "server.key",
            "-out",
            "server.crt",
        ],
        cwd=tls,
        check=True,
        timeout=45,
        stdin=subprocess.DEVNULL,
        stderr=subprocess.PIPE,
    )
    key = secrets.token_urlsafe(24)
    (directory / "demo-key.txt").write_text(key, encoding="ascii")
    digest = hashlib.sha256(key.encode()).hexdigest()
    (directory / "portal.env").write_text(
        f"DEMO_KEY_SHA256={digest}\n", encoding="ascii"
    )


def _require_private_file(path: Path) -> None:
    if path.is_symlink() or not path.is_file() or path.stat().st_nlink != 1:
        raise ValueError(f"Missing or unsafe credential file: {path.name}")
    if os.name == "posix" and path.stat().st_mode & 0o077:
        raise ValueError(f"Restrict permissions for {path.name}")


def prepare(directory: Path = RUNTIME) -> Path:
    """Create once. Reject incomplete bundles instead of replacing evidence."""
    if not directory.exists() and not directory.is_symlink():
        previous = os.umask(0o077)
        try:
            _generate(directory)
        finally:
            os.umask(previous)

    tls = directory / "tls"
    for folder in (directory, tls):
        if folder.is_symlink() or not folder.is_dir():
            raise ValueError("Invalid credential directory")
    cert = tls / "server.crt"
    key = tls / "server.key"
    demo = directory / "demo-key.txt"
    env = directory / "portal.env"
    for path in (cert, key, demo, env):
        _require_private_file(path)
    token = demo.read_bytes()
    digest = hashlib.sha256(token).hexdigest()
    if (
        not re.fullmatch(rb"[A-Za-z0-9_-]{32}", token)
        or env.read_text(encoding="ascii") != f"DEMO_KEY_SHA256={digest}\n"
    ):
        raise ValueError("Invalid demo credentials")

    ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER).load_cert_chain(cert, key, password=b"")
    subprocess.run(
        [
            "openssl",
            "verify",
            "-check_ss_sig",
            "-purpose",
            "sslserver",
            "-verify_hostname",
            "localhost",
            "-trusted",
            str(cert),
            str(cert),
        ],
        check=True,
        timeout=10,
        stdout=subprocess.DEVNULL,
    )
    san = subprocess.check_output(
        ["openssl", "x509", "-in", str(cert), "-noout", "-ext", "subjectAltName"],
        text=True,
        timeout=10,
    )
    if san.splitlines()[-1].strip() != "DNS:localhost":
        raise ValueError("Expected only DNS:localhost")
    return cert
