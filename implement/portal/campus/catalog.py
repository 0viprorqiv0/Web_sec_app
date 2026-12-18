from flask import abort
from sqlalchemy import text
from sqlalchemy.engine import Connection

from .database import rows, one
from .domain import Slot, registration_status


def course_slot(course) -> Slot:
    return Slot(course.weekday, course.start_minute, course.end_minute)


def check_schedule(conn: Connection, section_id: str, slot: Slot) -> None:
    # Serialize timetable edits with enrollments across both branches.
    conn.execute(text("SELECT pg_advisory_xact_lock(491,1)"))
    if not one(conn, "SELECT id FROM section WHERE id=:id FOR UPDATE", id=section_id):
        abort(404)
    if one(
        conn,
        """SELECT 1 FROM enrollment a JOIN enrollment b ON a.student_id=b.student_id
         JOIN section c ON b.section_id=c.id WHERE a.section_id=:id AND b.section_id<>:id
         AND c.weekday=:day AND c.start_minute<:end AND c.end_minute>:start LIMIT 1""",
        id=section_id,
        day=slot.day,
        start=slot.start,
        end=slot.end,
    ):
        abort(409, "Lịch mới trùng với một lớp sinh viên đang học.")


def catalog(conn: Connection, student=None, section_id=None) -> list[dict]:
    courses = rows(
        conn,
        """
        SELECT c.*, coalesce(t.n,0) AS used,capacity-coalesce(t.n,0) AS available,e.receipt_id
        FROM section c LEFT JOIN (SELECT section_id,count(*) n FROM enrollment GROUP BY section_id) t
        ON t.section_id=c.id LEFT JOIN enrollment e ON e.section_id=c.id AND e.student_id=:student
        WHERE CAST(:section AS uuid) IS NULL OR c.id=:section OR e.receipt_id IS NOT NULL
        ORDER BY c.course_code""",
        student=student,
        section=section_id,
    )
    mine = [
        (course.course_code, course_slot(course))
        for course in courses
        if course.receipt_id
    ]
    catalog_entries = []
    for course in courses:
        slot = course_slot(course)
        conflict = next(
            (
                code
                for code, existing in mine
                if code != course.course_code and existing.overlaps(slot)
            ),
            None,
        )
        status = registration_status(
            bool(course.receipt_id), course.opened, course.available, bool(conflict)
        )
        catalog_entries.append(
            dict(
                course,
                day=slot.day,
                start=slot.start,
                end=slot.end,
                state=status.value,
                eligible=status.eligible,
                conflict=conflict,
            )
        )
    return catalog_entries
