"""Create the initial lab account once, never overwrite an existing password."""

import secrets
import subprocess
from pathlib import Path

root = Path(__file__).resolve().parents[1]
password = secrets.token_urlsafe(18)
path = root / "secrets/admin.local.md"
with path.open("x", encoding="utf8") as file:
    path.chmod(0o600)
    file.write(f"ADMIN\n{password}\n")
query = f"""INSERT INTO student(student_code,full_name,role,password_hash)
VALUES ('ADMIN','Quản trị viên','admin',crypt('{password}',gen_salt('bf',11)))
ON CONFLICT DO NOTHING RETURNING student_code;"""
result = subprocess.run(
    [
        "docker",
        "compose",
        "-f",
        "infra/compose.yaml",
        "exec",
        "-T",
        "-u",
        "postgres",
        "db",
        "psql",
        "-XAtq",
        "-d",
        "campus",
    ],
    cwd=root,
    input=query.encode(),
    capture_output=True,
)
if result.returncode or result.stdout.strip() != b"ADMIN":
    path.unlink()
    raise SystemExit("Admin already exists or DB unavailable. No password changed.")
print("Read secrets/admin.local.md and change password after login.")
