from time import perf_counter

from flask import g
from sqlalchemy import text

from .database import branch, rows

OK = "Thành công"
PAGE_SIZE = 50


def record(conn, action, target, outcome=OK, course=None, receipt=None, actor=None):
    conn.execute(
        text("""
        INSERT INTO activity(actor,action,target,outcome,section_id,receipt,branch,elapsed,request_id,source,detail)
        VALUES (:who,:action,:target,:outcome,:course,:receipt,:branch,:ms,:request_id,'portal',
                (SELECT to_jsonb(c) FROM section c WHERE c.id=:course))
    """),
        dict(
            who=actor or g.student.id,
            action=action,
            target=target,
            outcome=outcome,
            course=course,
            receipt=receipt,
            branch=branch,
            request_id=g.request_id,
            ms=round((perf_counter() - g.started) * 1000),
        ),
    )


def events(conn, student=None, course=None, audit=False, page=1, limit=PAGE_SIZE):
    where = []
    if not audit:
        where.append("a.section_id IS NOT NULL")
    if student:
        where.append("a.actor=:student")
    if course:
        where.append("a.section_id=:course")
    clause = " WHERE " + " AND ".join(where) if where else ""
    entries = rows(
        conn,
        """SELECT a.*,s.student_code,s.full_name,s.role,
        to_char(happened AT TIME ZONE 'Asia/Ho_Chi_Minh','DD/MM/YYYY HH24:MI:SS.MS') stamp,
        to_char(happened AT TIME ZONE 'Asia/Ho_Chi_Minh','YYYY-MM-DD') AS event_day,
        e.receipt_id AS current_receipt
        FROM activity a JOIN student s ON s.id=a.actor
        LEFT JOIN enrollment e ON e.receipt_id=a.receipt"""
        + clause
        + " ORDER BY happened DESC,a.id DESC LIMIT :limit OFFSET :offset",
        limit=limit + 1,
        offset=(page - 1) * limit,
        student=student,
        course=course,
    )

    return entries[:limit], len(entries) > limit
