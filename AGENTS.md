# AGENTS.md — Repository & AI Assistant Rules

This repository supports two closely related university course deliverables around SSL/TLS and HTTPS web servers. Read these rules before editing any file or running any lab/scan command.

## 1. Dual Course Scope (Web Security vs. Pentest)

- **Web Security deliverable** (`Docs/Report.md`, `Docs/research/layout.md`, `implement/System-Design.md`):
  Focuses on TLS architecture, cryptography, X.509 trust/SAN validation, and the Student Portal HTTPS architecture (HAProxy TCP passthrough, Nginx + Apache, Flask, PostgreSQL mTLS).
- **Pentest deliverable** (`Docs/Pentest-Report.md`, `Docs/Pentest-Rules-of-Engagement.md`, `Docs/TestSSL-Runbook-and-Defense-QA.md`, `implement/`):
  Focuses on **"TLS/SSL Configuration Assessment of Web Servers with testssl.sh"**.
  It evaluates intentionally misconfigured **baseline** vs. **hardened** profiles on Nginx and Apache using independent target ports:
  - `nginx-baseline`: `https://localhost:8443` (and HTTP baseline `http://localhost:8080`)
  - `apache-baseline`: `https://localhost:8444`
  - `nginx-hardened`: `https://localhost:9443`
  - `apache-hardened`: `https://localhost:9444`
- **Do NOT scan HAProxy `:443` round-robin for `testssl.sh` assessment:**
  In `implement/System-Design.md`, HAProxy `:443` distributes new TCP connections across Nginx and Apache. Because `testssl.sh` opens dozens to hundreds of TCP connections per scan, scanning a shared round-robin `:443` listener interleaves Nginx and Apache probes and corrupts results. Always scan each web server profile directly on its dedicated port.

## 2. Windows & WSL 2 Execution Rules

- **Never run Docker Compose, Unix-socket volumes, private keys, or `testssl.sh` scripts directly from `/mnt/c/...` paths with spaces (e.g., `/mnt/c/Users/.../pentest prj/Web_sec_app`).**
  Windows NTFS (`drvfs`) mounts report `0777` file permissions (breaking `chmod 600` on private keys), fail on Unix domain sockets, and expose unquoted-space bugs. Always work from a WSL 2 `ext4` directory (such as `~/projects/Web_sec_app`) for runtime execution.
- **Quote all path variables in shell scripts** (`"$VAR"`).
- **Enforce LF (`\n`) line endings** on all `*.sh`, `*.conf`, `*.cnf`, `Dockerfile*`, `*.yml`, `*.yaml`, `*.py`, `.env.example`, `.editorconfig`, and `.gitattributes` files. Never introduce CRLF (`\r\n`).

## 3. Valid `testssl.sh` CLI Rules

- Use **ONLY valid `testssl.sh` flags**:
  - Target SNI + explicit IP decoupling: `testssl.sh --ip=127.0.0.1 https://localhost:8443`
  - Local lab CA verification: `--add-ca path/to/ca.crt`
  - Assessment flags: `-p` (protocols), `-S` (server defaults), `-P` (server preference), `-E` / `-e` (ciphers per proto / all ciphers), `-U` (vulnerabilities), `-h` (HTTP security headers), `-oA <prefix>` (output all formats: JSON/HTML/CSV/log)
- **NEVER use `--sni` or `--servername` with `testssl.sh`:**
  Neither flag exists in `testssl.sh` (`-servername` belongs to `openssl s_client`). Use `--ip=<ip> https://<hostname>:<port>` instead.
- **OpenSSL 3.x baseline rule:**
  Modern Debian/Ubuntu OpenSSL 3.x (`SECLEVEL=2`) disables TLS 1.0/1.1 and weak CBC/RSA ciphers by default. Baseline vulnerable targets in `implement/nginx/` and `implement/apache/` must load their `openssl-legacy.cnf` (`@SECLEVEL=0`, `MinProtocol = None`) so vulnerable protocols/ciphers are actually served and testable.

## 4. Evidence Integrity & Authorized Scope

- **Never fabricate Phase 3 data or test outputs.**
  Do not invent `testssl.sh` logs, cipher lists, OpenSSL outputs, timestamps, latency metrics, or CVSS calculations before executing the actual lab. Keep unverified fields explicitly marked as pending (`[PENDING]` / `Chưa đo`).
- **Authorized targets only:**
  Only scan local lab endpoints (`localhost` / `127.0.0.1` containers defined in `Docs/Pentest-Rules-of-Engagement.md`). Never run `testssl.sh` against external university portals, third-party domains, or production servers without explicit written authorization.
- **Never commit secrets or raw generated artifacts:**
  Keep `*.key`, `*.pem`, `*.crt`, `*.csr`, `*.srl`, `.env`, `/implement/certs/out/`, and `/implement/pentest-results/raw/` out of Git.

## 5. Preserving Leader & Team Documents

- **Preserve existing leader documents (`Docs/Report.md` Ch. 1–5, `Docs/research/layout.md`, `Docs/research/notes.md`, `implement/System-Design.md`) unless explicitly scoped to edit them.**
- When adding to `Docs/Report.md`, follow `Docs/research/notes.md` (note: `1. Introduction` body text must remain strictly 300 words; maintain consistent numbering and visible references).
- Keep all internal markdown links, image embeds (`![]()`), and relative paths valid from the file's directory.
