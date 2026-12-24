# TLS/SSL Configuration Assessment of Web Servers with testssl.sh

This branch contains the isolated Nginx and Apache comparison lab. Use only the authorized local environment. The baseline profiles deliberately enable obsolete security settings.

## Quick start

Use Ubuntu on WSL 2 with Docker Desktop integration, Docker Compose with `--wait`, Bash, OpenSSL 3 and curl. Keep the checkout on ext4 outside `/mnt/c`.

```sh
cd ~
git clone --single-branch --branch feat/pentest https://github.com/0viprorqiv0/Web_sec_app.git tls-pentest
cd tls-pentest
sh start-pentest.sh
```

For an existing checkout, run only `sh start-pentest.sh` from its root. The launcher prints the local login URLs after startup. It does not start a scan.

From PowerShell, use this command after cloning to the location above.

```powershell
wsl.exe -d Ubuntu --cd '~' --exec sh tls-pentest/start-pentest.sh
```

| Action | Ubuntu command from the repository root |
|---|---|
| Check status | `(cd pentest && docker compose -f compose.yaml ps)` |
| Stop services | `(cd pentest && docker compose -f compose.yaml stop)` |

## Documentation

- [Rules of engagement](Docs/pentest/Pentest-Rules-of-Engagement.md)
- [Lab architecture and setup](pentest/README.md)
- [Theoretical foundations](Docs/pentest/report_pentest.md)
- [Practical report, chapters 5–7](pentest/Pentest-Testssl.md) · [PDF](pentest/Pentest-Testssl.pdf) · [Word](pentest/Pentest-Testssl.docx)
- [Assessment findings](Docs/pentest/Pentest-Report.md)
- [Comparison guide](Docs/pentest/Trinh-Tu-So-Sanh-Baseline-Hardened.md)

Private keys, local configuration and raw evidence remain outside this branch.
