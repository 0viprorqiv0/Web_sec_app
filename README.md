# SSL/TLS Security Protocol & HTTPS Sample Website (`WebSecApp`)

Study the SSL/TLS security protocol: architecture, operation and applications. Set up a sample website running on HTTPS protocol using a self-signed SSL certificate (OpenSSL).

## Architecture

Docker Compose (`websecapp-tls`) runs two isolated containers on a single host:

- **Nginx (`nginx:1.30`)** terminates TLS 1.2 and TLS 1.3 on `127.0.0.1:1000` (`443/tcp`) using a local RSA-3072 self-signed certificate for `DNS:localhost`. In `compare` mode, it also opens `127.0.0.1:1001` (`80/tcp`) strictly for the stateless `/demo/login` fixture so HTTP and HTTPS traffic can be compared side by side on the loopback interface.
- **Flask (`python:3.14-slim` + Gunicorn)** runs on port `8000/tcp` inside an internal Docker bridge (`backend`) with no published host port, a read-only root filesystem, `cap_drop: [ALL]`, and `no-new-privileges:true`.

All credentials and certificates are generated locally under `websecapp/.runtime/` on first run and excluded from Git.

## Quick Start

Requirements: Python 3.11+ with SSL support, OpenSSL 3.x, Docker Desktop (Linux containers), and Docker Compose with `--wait`. Run commands from the repository root in Git Bash or Ubuntu/WSL:

```sh
sh start-web.sh
```

Wait until the script prints `WebSecApp checks passed. Ready to sign in.`, then open:

- HTTP comparison sample: `http://localhost:1001/demo/login`
- HTTPS comparison sample: `https://localhost:1000/demo/login`
- Protected student portal: `https://localhost:1000/login` (key in `websecapp/.runtime/demo-key.txt`)

Common launcher commands:

| Action | Command |
|---|---|
| Start HTTP + HTTPS comparison | `sh start-web.sh compare` |
| Start HTTPS only (close port `1001`) | `sh start-web.sh start` |
| Show service health and ports | `sh start-web.sh status` |
| Verify served certificate and `/login` | `sh start-web.sh verify` |
| Run integration checks without rebuild | `sh start-web.sh check --compare` |
| Stop containers (keep local credentials) | `sh start-web.sh stop` |

On PowerShell with Git for Windows, invoke `& "C:\Program Files\Git\bin\bash.exe" ./start-web.sh`, or run Python directly (`python websecapp/lab.py compare` followed by `python websecapp/check_lab.py --compare`).

## Offline Verification

Use a dedicated virtual environment for offline checks without starting Docker:

```sh
python -m venv websecapp/.venv/qa
source websecapp/.venv/qa/bin/activate   # or Scripts/activate on Windows Python
python -m pip install -r websecapp/requirements-test.txt
python -m pytest -q websecapp/tests --tb=short
sh -n start-web.sh
sh tests/test_quick_start.sh
```

## Documentation and Repository Structure

| Path | Description |
|---|---|
| [Docs/websecapp/Report.md](Docs/websecapp/Report.md) | Complete 25-page English technical report (Chapters 1–9, 18 tables, 7 curated figures, 37 references) |
| [Docs/websecapp/layout.md](Docs/websecapp/layout.md) | 25-page report outline and page-by-page index |
| [Docs/websecapp/Glossary.md](Docs/websecapp/Glossary.md) | Alphabetical glossary of 44 SSL/TLS, PKI, and lab terms |
| [Docs/websecapp/research/README.md](Docs/websecapp/research/README.md) | Theoretical research drafts and SVG/PNG diagrams |
| [websecapp/README.md](websecapp/README.md) | Lab setup, certificate verification, and sample account guide |
| [websecapp/TESTING.md](websecapp/TESTING.md) | Detailed test matrix (offline, OpenSSL, Wireshark, manual, infrastructure, `testssl.sh`) |
| [websecapp/Ke-hoach-SSL-TLS.md](websecapp/Ke-hoach-SSL-TLS.md) | Six-stage SSL/TLS lab design plan |
| `websecapp/` | Flask portal, Nginx TLS config, Compose files, and automated pytest suite |
| `images/` | Verified, redacted browser and Wireshark evidence screenshots |
| `start-web.sh` | Launcher script with automatic readiness and integration checks |
| `tests/test_quick_start.sh` | Isolated mock test suite verifying `start-web.sh` behavior |

## Security and Evidence Hygiene

- Never commit private keys (`server.key`), certificates (`server.crt`), `portal.env`, `demo-key.txt`, `.env` files, or raw `.pcapng` captures.
- Only synthetic accounts (`sample01` and `student01`) are used in this lab. Cookie token values are redacted in published Wireshark screenshots.
- The certificate is strictly self-signed for `DNS:localhost` (`basicConstraints=critical,CA:FALSE`); do not reuse it outside local loopback testing.
