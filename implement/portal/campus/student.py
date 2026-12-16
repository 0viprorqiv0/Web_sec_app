from flask import Blueprint, abort, g, redirect, render_template, request
from sqlalchemy import text

from .activity import events, record, OK
from .catalog import catalog
from .database import change, db, one
from .domain import Status
from .responses import issue
from .validation import parse_uuid, page_number

student = Blueprint("student", __name__)


@student.get("/dashboard")
@student.get("/timetable")
@student.get("/sections")
@student.get("/history")
@student.get("/profile")
def student_view():
    page = request.path[1:]
    number = page_number() if page == "history" else 1
    with db.connect() as conn:
        courses = [] if page == "history" else catalog(conn, g.student.id)
        history, has_more = (
            events(conn, student=g.student.id, page=number)
            if page == "history"
            else ([], False)
        )
    mine = sorted(
        [c for c in courses if c["receipt_id"]], key=lambda c: (c["day"], c["start"])
    )
    return render_template(
        "student.html",
        page=page,
        courses=courses,
        mine=mine,
        history=history,
        number=number,
        has_more=has_more,
    )


def receipt_view(conn, receipt):
    event = one(
        conn,
        """SELECT a.*,to_char(happened AT TIME ZONE 'Asia/Ho_Chi_Minh',
        'HH24:MI:SS · DD/MM/YYYY') stamp,e.receipt_id AS current_receipt
        FROM activity a LEFT JOIN enrollment e ON e.receipt_id=a.receipt
        WHERE a.receipt=:id AND a.actor=:student AND a.action='Đăng ký' AND a.outcome='Thành công'
        """,
        id=receipt,
        student=g.student.id,
    )
    if not event:
        abort(404)
    g.receipt = receipt
    return render_template("receipt.html", page="receipt", event=event)


@student.get("/receipts/<uuid:receipt>")
def receipt_page(receipt):
    with db.connect() as conn:
        return receipt_view(conn, receipt)


@student.post("/enrollments")
def enroll():
    section_id = parse_uuid(request.form.get("section", ""))
    student_id = g.student.id
    with db.begin() as conn:
        # Timetable edits wait for active registrations, independent students still run in parallel.
        conn.execute(text("SELECT pg_advisory_xact_lock_shared(491,1)"))
        # Serialize simultaneous choices by this student as well as the last seat.
        conn.execute(
            text("SELECT pg_advisory_xact_lock(hashtext(:key))"),
            dict(key=str(student_id)),
        )
        section = one(
            conn, "SELECT * FROM section WHERE id=:id FOR UPDATE", id=section_id
        )
        if not section:
            abort(404)
        course = next(
            entry
            for entry in catalog(conn, student_id, section_id)
            if entry["id"] == section_id
        )
        receipt = course["receipt_id"]
        outcome = course["state"]
        if course["eligible"]:
            receipt = conn.scalar(
                text("""INSERT INTO enrollment(student_id,section_id)
                VALUES (:student_id,:section_id) RETURNING receipt_id"""),
                dict(student_id=student_id, section_id=section_id),
            )
            outcome = OK
        record(conn, "Đăng ký", section.course_code, outcome, section_id, receipt)
        if receipt:
            return receipt_view(conn, receipt)
    return issue("Lớp đã đầy" if outcome == Status.FULL else outcome)


@student.post("/cancel/<uuid:receipt>")
def cancel(receipt):
    with db.begin() as conn:
        course = one(
            conn,
            """SELECT c.* FROM section c JOIN enrollment e ON c.id=e.section_id
            WHERE e.receipt_id=:rid AND student_id=:student_id FOR UPDATE OF c""",
            rid=receipt,
            student_id=g.student.id,
        )
        if not course:
            abort(404)
        change(conn, "cancel", id=str(receipt))
        record(conn, "Hủy đăng ký", course.course_code, "Đã hủy", course.id, receipt)
    return redirect("/sections?cancelled=1", 303)
