from dataclasses import dataclass
from enum import StrEnum


@dataclass(frozen=True)
class Slot:
    day: int
    start: int
    end: int

    def overlaps(self, other: "Slot") -> bool:
        return (
            self.day == other.day and self.start < other.end and other.start < self.end
        )

    @property
    def label(self) -> str:
        return f"Thứ {self.day} · {self.start//60:02}:{self.start%60:02} – {self.end//60:02}:{self.end%60:02}"


class Status(StrEnum):
    REGISTERED = "Đã đăng ký"
    CLOSED = "Tạm đóng"
    FULL = "Đã hết chỗ"
    CONFLICT = "Trùng lịch"
    LAST = "Còn 1 chỗ"
    OPEN = "Còn chỗ"

    @property
    def eligible(self) -> bool:
        return self in (Status.LAST, Status.OPEN)


def registration_status(
    has_receipt: bool, is_open: bool, available: int, has_conflict: bool
) -> Status:
    if has_receipt:
        return Status.REGISTERED
    if not is_open:
        return Status.CLOSED
    if available <= 0:
        return Status.FULL
    if has_conflict:
        return Status.CONFLICT
    return Status.LAST if available == 1 else Status.OPEN
