"""Separate the stateless comparison from the HTTPS student session."""

import hashlib
import secrets

from flask import (
    Blueprint,
    Response,
    abort,
    current_app,
    redirect,
    render_template,
    request,
    session,
    url_for,
)

portal = Blueprint("portal", __name__)
SAMPLE_STUDENT = "sample01"
LESSONS = (
    ("Monday", "08:30", "Network Architecture", "B.201"),
    ("Tuesday", "10:15", "Applied Cryptography", "A.304"),
    ("Wednesday", "13:30", "Web Security", "Lab 02"),
    ("Thursday", "09:00", "Operating Systems", "B.105"),
    ("Friday", "14:00", "Software Engineering", "A.202"),
)


@portal.get("/healthz")
def health() -> dict[str, str]:
    """Expose readiness only on the private network."""
    return {"status": "ok"}


@portal.get("/compare")
def legacy_compare() -> Response:
    """Keep existing comparison bookmarks on the same transport."""
    return redirect(url_for("portal.demo_login"))


def _check_sample_form() -> None:
    """Accept only the public fixture, including exactly one of each field."""
    if request.mimetype != "application/x-www-form-urlencoded":
        abort(400)
    expected = {
        "student_id": SAMPLE_STUDENT,
        "password": current_app.config["SAMPLE_PASSWORD"],
    }
    if request.is_secure:
        _check_csrf()
        expected["csrf_token"] = session["csrf"]
    if request.form.to_dict(flat=False) != {k: [v] for k, v in expected.items()}:
        abort(400)


def _sample_schedule() -> str:
    return render_template("timetable.html", lessons=LESSONS, sample=SAMPLE_STUDENT)


@portal.route("/demo/login", methods=["GET", "POST"])
def demo_login() -> str | Response:
    """Simulate a sign-in without granting a private portal session."""
    if request.args:
        abort(400)
    if request.method == "POST":
        _check_sample_form()
        if not request.is_secure:
            return _sample_schedule()
        session.permanent = True
        session["preview"] = secrets.token_urlsafe()
        current_app.extensions["sample_session"] = session["preview"]
        return redirect(url_for("portal.demo_timetable"), code=303)
    if request.is_secure:
        session.setdefault("csrf", secrets.token_urlsafe())
    return render_template(
        "demo_login.html",
        sample=SAMPLE_STUDENT,
        sample_password=current_app.config["SAMPLE_PASSWORD"],
    )


def _has_preview() -> bool:
    preview = session.get("preview")
    return bool(preview) and preview == current_app.extensions.get("sample_session")


@portal.get("/demo/timetable")
def demo_timetable() -> str | Response:
    """Reload the sample schedule only within an HTTPS demo session."""
    if not _has_preview():
        return redirect(url_for("portal.demo_login"))
    return _sample_schedule()


@portal.post("/demo/logout")
def demo_logout() -> Response:
    """End the preview without changing a separate portal sign-in."""
    _check_csrf()
    if _has_preview():
        current_app.extensions.pop("sample_session")
    session.pop("preview", None)
    if not _signed_in():
        session.clear()
    return redirect(url_for("portal.demo_login"), code=303)


def _check_csrf() -> None:
    expected = session.get("csrf")
    supplied = request.form.get("csrf_token", "")
    if not expected or not secrets.compare_digest(expected.encode(), supplied.encode()):
        abort(403)


def _signed_in() -> bool:
    """One live session for the single demo account and single worker."""
    active = current_app.extensions.get("demo_session")
    return active is not None and active == session.get("sid")


@portal.get("/")
def index() -> Response:
    """Send the visitor to the page for the current session."""
    return redirect(url_for("portal.timetable" if _signed_in() else "portal.login"))


@portal.route("/login", methods=["GET", "POST"])
def login() -> tuple[str, int] | Response:
    """Compare the random access key and rotate state after sign-in."""
    failed = request.method == "POST"
    if failed:
        _check_csrf()
        provided = hashlib.sha256(request.form.get("password", "").encode()).hexdigest()
        valid = secrets.compare_digest(current_app.config["DEMO_KEY_SHA256"], provided)
        if valid and request.form.get("student_id") == "student01":
            session.clear()
            session.permanent = True
            session.update(
                student="student01",
                csrf=secrets.token_urlsafe(),
                sid=secrets.token_urlsafe(),
            )
            current_app.extensions["demo_session"] = session["sid"]
            current_app.logger.info("login_success")
            return redirect(url_for("portal.timetable"), code=303)
        current_app.logger.warning("login_rejected")
    session.setdefault("csrf", secrets.token_urlsafe())
    return render_template("login.html", failed=failed), 401 if failed else 200


@portal.get("/timetable")
def timetable() -> str | Response:
    """Display only synthetic course data to the signed-in student."""
    if not _signed_in():
        return redirect(url_for("portal.login"))
    return render_template("timetable.html", lessons=LESSONS)


@portal.post("/logout")
def logout() -> Response:
    """Clear the signed cookie only on a valid form submission."""
    _check_csrf()
    if _signed_in():
        current_app.extensions.pop("demo_session")
    session.clear()
    return redirect(url_for("portal.login"), code=303)
