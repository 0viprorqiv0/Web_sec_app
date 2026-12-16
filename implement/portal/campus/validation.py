import re
from uuid import UUID
from unicodedata import category

from flask import abort, request

from .domain import Slot


def field(name: str, limit: int = 100) -> str:
    value = request.form.get(name, "").strip()
    if (
        not value
        or len(value) > limit
        or any(category(char) in {"Cc", "Cf"} for char in value)
    ):
        abort(409, "Vui lòng kiểm tra dữ liệu trong biểu mẫu.")
    return value


def parse_uuid(value: str) -> UUID:
    try:
        identifier = UUID(value)
    except ValueError:
        abort(400)
    if str(identifier) != value.lower():
        abort(400)
    return identifier


def validate_email(value: str) -> str:
    local, _, domain = value.partition("@")
    labels = domain.split(".")
    if (
        len(value) > 100
        or not re.fullmatch(r"[A-Za-z0-9_+.%'-]{1,64}", local)
        or local.startswith(".")
        or local.endswith(".")
        or ".." in local
        or len(labels) < 2
        or any(
            not re.fullmatch(r"[a-zA-Z0-9](?:[a-zA-Z0-9-]{0,61}[a-zA-Z0-9])?", label)
            for label in labels
        )
    ):
        abort(409, "Địa chỉ email không hợp lệ.")
    return value


def valid_password(value: str, minimum: int = 8) -> bool:
    # pgcrypto bcrypt consumes at most 72 bytes.
    return "\x00" not in value and minimum <= len(value.encode()) <= 72


def parse_number(value: str, lower: int, upper: int) -> int:
    if not re.fullmatch(r"[0-9]{1,5}", value) or not lower <= int(value) <= upper:
        abort(409, "Giá trị nằm ngoài phạm vi cho phép.")
    return int(value)


def parse_slot(day: str, start: str, end: str) -> Slot:
    def minutes(clock: str) -> int:
        if not re.fullmatch(r"[0-9]{2}:[0-5][0-9]", clock):
            abort(409, "Giờ học không hợp lệ.")
        return int(clock[:2]) * 60 + int(clock[3:])

    slot = Slot(parse_number(day, 2, 7), minutes(start), minutes(end))
    if not 420 <= slot.start < slot.end <= 1050:
        abort(409, "Kiểm tra giờ học từ 07:00 đến 17:30.")
    return slot


def student_fields(is_new: bool) -> dict:
    fields = {
        "name": field("name"),
        "email": validate_email(field("email")),
        "major": field("major"),
        "class": field("class", 40),
    }
    if is_new:
        password = request.form.get("password", "")
        if not valid_password(password):
            abort(409, "Mật khẩu phải có từ 8 đến 72 byte.")
        fields["password"] = password
    else:
        fields["active"] = "active" in request.form
    return fields


def course_fields(slot: Slot) -> dict:
    return dict(
        title=field("title"),
        slot=slot.label,
        credits=parse_number(field("credits"), 1, 20),
        capacity=parse_number(field("capacity"), 1, 10000),
        opened="opened" in request.form,
    )


def page_number() -> int:
    value = request.args.get("p", "1")
    if not re.fullmatch("[1-9][0-9]{0,4}", value):
        abort(400)
    return int(value)
