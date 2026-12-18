import re

from flask import Blueprint, abort, redirect, render_template, request
from sqlalchemy import text

from .activity import events, record, PAGE_SIZE
from .catalog import catalog, check_schedule
from .database import change, db, one, rows
from .validation import (
    field,
    course_fields,
    student_fields,
    parse_slot,
    parse_uuid,
    page_number,
)

admin = Blueprint("admin", __name__)
PROFILE = "s.id,s.student_code,s.full_name,s.email,s.class_name,s.major,s.role,s.active"


@admin.get("/admin/registrations/revision")
def revision():
    with db.connect() as conn:
        return {
            "revision": conn.scalar(text("SELECT revision FROM registration_totals"))
        }


@admin.get("/admin")
@admin.get("/admin/students")
@admin.get("/admin/courses")
@admin.get("/admin/registrations")
@admin.get("/admin/logs")
@admin.get("/admin/demo")
@admin.get("/admin/course/<uuid:course_id>")
def management(course_id=None):
    page = "course" if course_id else request.path.split("/")[-1]
    number = page_number()
    with db.connect().execution_options(isolation_level="REPEATABLE READ") as conn:
        totals = (
            one(conn, "SELECT * FROM registration_totals")
            if page == "registrations"
            else None
        )
        courses = (
            catalog(conn) if page in {"admin", "course", "courses", "demo"} else []
        )
        selected = next((c for c in courses if c["id"] == course_id), None)
        if course_id and not selected:
            abort(404)
        student_count = (
            conn.scalar(text("SELECT count(*) FROM student WHERE role='student'"))
            if page == "admin"
            else None
        )
        people = (
            rows(
                conn,
                f"""SELECT {PROFILE},count(e.receipt_id) AS total,
            string_agg(c.course_code||' · '||c.time_slot,', ' ORDER BY c.time_slot) AS schedule
            FROM student s LEFT JOIN enrollment e ON s.id=e.student_id LEFT JOIN section c ON c.id=e.section_id
            WHERE s.role='student' GROUP BY s.id ORDER BY s.student_code LIMIT :limit OFFSET :offset""",
                limit=PAGE_SIZE + 1,
                offset=(number - 1) * PAGE_SIZE,
            )
            if page == "students"
            else []
        )
        history, has_more = ([], False)
        if page in {"admin", "logs", "registrations"} or (
            selected and request.args.get("tab") == "events"
        ):
            history, has_more = events(
                conn,
                course=course_id,
                audit=page == "logs",
                page=number,
                limit=5 if page == "admin" else PAGE_SIZE,
            )
        roster = (
            rows(
                conn,
                """SELECT student_code,full_name,receipt_id,
            to_char(created_at AT TIME ZONE 'Asia/Ho_Chi_Minh','DD/MM/YYYY HH24:MI:SS') AS stamp
            FROM enrollment e JOIN student s ON e.student_id=s.id WHERE section_id=:id
            ORDER BY created_at,receipt_id LIMIT :limit OFFSET :offset""",
                limit=PAGE_SIZE + 1,
                offset=(number - 1) * PAGE_SIZE,
                id=course_id,
            )
            if selected and request.args.get("tab") != "events"
            else []
        )
    return render_template(
        "admin.html",
        page=page,
        courses=courses,
        selected=selected,
        people=people[:PAGE_SIZE],
        student_count=student_count,
        history=history,
        roster=roster[:PAGE_SIZE],
        number=number,
        has_more=has_more or len(people) > PAGE_SIZE or len(roster) > PAGE_SIZE,
        totals=totals,
    )


@admin.post("/admin/save/<kind>")
def save(kind):
    if kind not in ("student", "course"):
        abort(404)
    code = field("code", 20).upper()
    if not re.fullmatch(
        r"SV[A-Z0-9]+" if kind == "student" else r"[A-Z][A-Z0-9-]+", code
    ):
        abort(409, "Mã không hợp lệ.")
    raw_id = request.form.get("id")
    identifier = str(parse_uuid(raw_id)) if raw_id else None
    if kind == "student":
        fields = student_fields(identifier is None)
        target = "/admin/students"
    else:
        slot = parse_slot(field("day"), field("start"), field("end"))
        fields = course_fields(slot)
        target = "/admin/courses"
    with db.begin() as conn:
        if kind == "course" and identifier:
            check_schedule(conn, identifier, slot)
        change(conn, kind, id=identifier, code=code, **fields)
        record(
            conn,
            ("Cập nhật " if identifier else "Thêm ")
            + ("sinh viên" if kind == "student" else "học phần"),
            code,
        )
    return redirect(target + "?saved=1", 303)


@admin.post("/admin/demo/<op>")
def reset_demo(op):
    if op not in ("reset", "restore") or request.form.get("confirm") != "IT303":
        abort(400)
    with db.begin() as conn:
        change(conn, op)
        record(
            conn, "Đặt lại IT303" if op == "reset" else "Khôi phục mẫu", "SV001, SV002"
        )
    return redirect("/admin/demo?saved=1", 303)
