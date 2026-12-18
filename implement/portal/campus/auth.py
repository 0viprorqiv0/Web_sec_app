import hashlib
import os
import re
import secrets
from time import perf_counter
from uuid import uuid4

from flask import Blueprint, abort, g, redirect, render_template, request
from sqlalchemy import text

from .activity import record
from .database import db, one, change
from .validation import valid_password

auth = Blueprint("auth", __name__)
DEMO = os.getenv("MODE") == "demo"
COOKIE = "__Host-campus"


def digest(value: str) -> str:
    return hashlib.sha256(value.encode()).hexdigest()


def can_access(blueprint: str | None, endpoint: str, role: str) -> bool:
    if role not in {"admin", "student"}:
        return False
    return endpoint in {"home", "auth.logout", "auth.password"} or blueprint == role


def authorize():
    g.student = None
    g.admin = False
    g.started = perf_counter()
    incoming = request.headers.get("X-Request-ID", "")
    g.request_id = (
        incoming if re.fullmatch(r"[a-zA-Z0-9_@-]{1,64}", incoming) else uuid4().hex
    )
    if request.endpoint in ("static", "ready", None):
        return
    if DEMO:
        if request.path != "/login":
            return redirect("/login")
        if request.method == "POST" and request.form.to_dict(flat=False) != {
            "sample": ["SV-DEMO"]
        }:
            abort(400)
        return render_template("index.html", page="demo", sent=request.method == "POST")
    if (
        request.method == "POST"
        and request.mimetype != "application/x-www-form-urlencoded"
    ):
        abort(400)
    if request.method == "POST" and any(
        len(values) != 1 for _, values in request.form.lists()
    ):
        abort(400)
    token = request.cookies.get(COOKIE, "")
    g.key = digest(token)
    g.csrf = digest("csrf:" + token)
    if request.endpoint == "auth.login":
        if request.method == "POST" and request.headers.get("Origin") != os.getenv(
            "PORTAL_ORIGIN", "https://localhost"
        ):
            abort(403)
        return
    with db.connect() as conn:
        g.student = conn.execute(
            text("""
            SELECT s.id,student_code,s.full_name,s.role,s.email,s.major,s.class_name FROM student s JOIN app_session a ON s.id=a.student_id
            WHERE s.active AND token_hash=:key AND expires_at>now()
        """),
            {"key": g.key},
        ).first()
    if not g.student:
        return redirect("/login", 303)
    g.admin = g.student.role == "admin"
    if not can_access(request.blueprint, request.endpoint, g.student.role):
        abort(403)
    if request.method == "POST" and not secrets.compare_digest(
        g.csrf.encode(), request.form.get("csrf", "").encode()
    ):
        abort(403)


def reserve_attempt(conn, account_id) -> None:
    if not conn.scalar(text("SELECT allow_attempt(:account)"), {"account": account_id}):
        abort(429)


def authenticate(conn, code: str, password: str):
    if not re.fullmatch("[A-Z][A-Z0-9-]{1,19}", code) or not valid_password(
        password, 1
    ):
        return None
    account = conn.scalar(
        text("SELECT id FROM student WHERE student_code=:code AND active"),
        {"code": code},
    )
    if not account:
        return None
    # Check the current hash and create the session in the same transaction.
    reserve_attempt(conn, account)
    return one(
        conn,
        """SELECT id,role FROM student WHERE id=:account AND active
        AND password_hash=crypt(:password,password_hash)""",
        account=account,
        password=password,
    )


@auth.route("/login", methods=["GET", "POST"])
def login():
    if request.method != "POST":
        return render_template("index.html", page="login")
    code = request.form.get("code", "").strip().upper()
    password = request.form.get("password", "")

    with db.begin() as conn:
        user = authenticate(conn, code, password)
        if not user:
            return render_template("index.html", page="login", failed=True), 401
        token = secrets.token_urlsafe(32)
        conn.execute(
            text("DELETE FROM app_session WHERE expires_at<=now() OR token_hash=:key"),
            {"key": g.key},
        )
        conn.execute(
            text(
                "INSERT INTO app_session VALUES (:key,:id,now()+interval '30 minutes')"
            ),
            {"key": digest(token), "id": user.id},
        )
        record(conn, "Đăng nhập", code, actor=user.id)
    response = redirect("/admin" if user.role == "admin" else "/dashboard", 303)
    response.set_cookie(
        COOKIE, token, secure=True, httponly=True, samesite="Lax", max_age=1800
    )
    return response


@auth.post("/logout")
def logout():
    with db.begin() as conn:
        record(conn, "Đăng xuất", g.student.student_code)
        conn.execute(
            text("DELETE FROM app_session WHERE token_hash=:key"), {"key": g.key}
        )
    response = redirect("/login", 303)
    response.delete_cookie(COOKIE, secure=True, httponly=True, samesite="Lax")
    return response


@auth.post("/password")
def password():
    new = request.form.get("password", "")
    current = request.form.get("current", "")
    if (
        new != request.form.get("confirm")
        or not valid_password(new)
        or not valid_password(current, 1)
    ):
        abort(409, "Mật khẩu xác nhận phải trùng khớp. Dùng từ 8 đến 72 byte.")
    # Commit before changing the password so a rejected change also counts.
    with db.begin() as conn:
        reserve_attempt(conn, g.student.id)
    with db.begin() as conn:
        change(conn, "password", password=new, current=current)
        record(conn, "Đổi mật khẩu", g.student.student_code)
    return redirect(("/admin" if g.admin else "/profile") + "?saved=1", 303)
