import os
import json

from flask import g, abort
from sqlalchemy import create_engine, text
from sqlalchemy.engine import Connection, RowMapping

branch = os.environ["BRANCH"]
if branch not in {"portal_a", "portal_b"}:
    raise RuntimeError("Invalid portal branch")
db = create_engine(
    f"postgresql+psycopg://{branch}@db/campus",
    connect_args=dict(
        sslmode="verify-full",
        sslrootcert="/tmp/ca.pem",
        sslcert="/tmp/cert.pem",
        sslkey="/tmp/client.key",
        connect_timeout=2,
        options="-c statement_timeout=5000 -c lock_timeout=3000",
    ),
    pool_pre_ping=True,
    hide_parameters=True,
)


def rows(conn: Connection, query: str, **params) -> list[RowMapping]:
    return list(conn.execute(text(query), params).mappings())


def one(conn: Connection, query: str, **params) -> RowMapping | None:
    return conn.execute(text(query), params).mappings().one_or_none()


def change(conn: Connection, op: str, **fields) -> None:
    if not conn.scalar(
        text("SELECT portal_change(:key,:op,CAST(:data AS jsonb))"),
        dict(key=g.key, op=op, data=json.dumps(fields)),
    ):
        abort(409, "Kiểm tra thông tin đã nhập và trạng thái hiện tại.")
