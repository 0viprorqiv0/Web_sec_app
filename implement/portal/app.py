import logging

from flask import Flask, abort, g, redirect, request
from sqlalchemy import text
from sqlalchemy.exc import IntegrityError, SQLAlchemyError
from werkzeug.exceptions import HTTPException

from campus import responses
from campus.auth import auth, authorize
from campus.admin import admin
from campus.student import student
from campus.database import db

app = Flask(__name__)
app.config["MAX_CONTENT_LENGTH"] = 8192
app.logger.setLevel(logging.INFO)

app.register_blueprint(auth)
app.register_blueprint(admin)
app.register_blueprint(student)
app.before_request(authorize)
app.after_request(responses.audit)
app.register_error_handler(SQLAlchemyError, responses.unavailable)
app.register_error_handler(IntegrityError, responses.invalid_data)
for status in (400, 403, 404, 409, 413, 429):
    app.register_error_handler(status, responses.client_error)


@app.errorhandler(Exception)
def handle_exception(error):
    if isinstance(error, HTTPException):
        return error
    return responses.unexpected(error)


@app.get("/readyz")
def ready():
    if request.headers.get("X-Listener") != "8443":
        abort(404)
    with db.connect() as conn:
        conn.execute(
            text(
                "SELECT start_minute,revision FROM section CROSS JOIN registration_totals LIMIT 1"
            )
        )
    return "ok"


@app.get("/")
def home():
    return redirect("/admin" if g.admin else "/dashboard")
