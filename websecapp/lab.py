"""Manage the two-service loopback lab and check the served certificate."""

import argparse
import hashlib
import http.client
import ssl
import subprocess
import sys
from pathlib import Path

from credentials import RUNTIME, prepare

ROOT = Path(__file__).resolve().parent


def compose(*args: str, compare: bool = False) -> None:
    """Use only the named project files, never an implicit override."""
    files = ["-f", "compose.yaml"]
    if compare:
        files.extend(["-f", "compose.compare.yaml"])
    subprocess.run(
        ["docker", "compose", *files, *args],
        cwd=ROOT,
        check=True,
        timeout=300,
    )


def check_https(cert: Path) -> None:
    """Require TLS identity, exact certificate and a working form."""
    context = ssl.create_default_context(cafile=str(cert))
    client = http.client.HTTPSConnection("localhost", 1000, context=context, timeout=5)
    try:
        client.connect()
        served = client.sock.getpeercert(binary_form=True)
        if served != ssl.PEM_cert_to_DER_cert(cert.read_text(encoding="ascii")):
            raise ValueError("Served certificate differs from the local certificate")
        client.request("GET", "/login")
        response = client.getresponse()
        if response.status != 200 or b'name="csrf_token"' not in response.read(65536):
            raise ValueError("Login page unavailable")
        print("Server SHA-256:", hashlib.sha256(served).hexdigest())
    finally:
        client.close()


def check_demo(cert: Path, *, plain: bool) -> None:
    """Check only the public form without signing in or capturing traffic."""
    if plain:
        client = http.client.HTTPConnection("127.0.0.1", 1001, timeout=5)
    else:
        client = http.client.HTTPSConnection(
            "localhost",
            1000,
            context=ssl.create_default_context(cafile=str(cert)),
            timeout=5,
        )
    try:
        client.request("GET", "/demo/login", headers={"Host": "localhost"})
        response = client.getresponse()
        body = response.read(65536)
        if response.status != 200 or b'action="/demo/login"' not in body:
            raise ValueError(f"Sample sign-in unavailable on port {client.port}")
        if plain and ("Set-Cookie" in response.headers or b'name="csrf_token"' in body):
            raise ValueError("Unexpected session on the HTTP demo")
    finally:
        client.close()


def run() -> None:
    """Start in HTTPS-only mode unless comparison is explicitly requested."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "action",
        nargs="?",
        default="start",
        choices=["start", "compare", "stop", "prepare", "verify", "status"],
    )
    action = parser.parse_args().action
    if action == "status":
        compose("ps")
        return
    if action == "stop":
        compose("down", compare=True)
        return
    if action == "verify":
        check_https(RUNTIME / "tls/server.crt")
        return
    cert = prepare()
    if action == "prepare":
        return
    comparing = action == "compare"
    compose("config", "--quiet", compare=comparing)
    compose(
        "up",
        "-d",
        "--build",
        "--wait",
        "--wait-timeout",
        "90",
        "--force-recreate",
        compare=comparing,
    )
    check_https(cert)
    if comparing:
        check_demo(cert, plain=True)
        check_demo(cert, plain=False)
        print("HTTP sample:  http://localhost:1001/demo/login")
        print("HTTPS sample: https://localhost:1000/demo/login")
    print("Student portal: https://localhost:1000/login")
    print("Demo key file:", RUNTIME / "demo-key.txt")


if __name__ == "__main__":
    try:
        run()
    except (
        OSError,
        ValueError,
        subprocess.SubprocessError,
        http.client.HTTPException,
    ) as exc:
        sys.exit(f"Lab check failed: {exc}")
