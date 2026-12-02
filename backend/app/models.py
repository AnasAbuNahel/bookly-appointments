from __future__ import annotations

import hashlib
import secrets
from datetime import UTC, datetime, time
from decimal import Decimal

from sqlalchemy import CheckConstraint, Column, ForeignKey, Index, Numeric, String, Table, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship
from werkzeug.security import check_password_hash, generate_password_hash

from .extensions import db


def utcnow() -> datetime:
    return datetime.now(UTC)


def hash_token(token: str) -> str:
    return hashlib.sha256(token.encode()).hexdigest()


service_staff = Table(
    "service_staff",
    db.metadata,
    Column("service_id", ForeignKey("service.id", ondelete="CASCADE"), primary_key=True),
    Column("staff_id", ForeignKey("staff.id", ondelete="CASCADE"), primary_key=True),
)


class Admin(db.Model):
    id: Mapped[int] = mapped_column(primary_key=True)
    email: Mapped[str] = mapped_column(String(255), unique=True)
    password_hash: Mapped[str] = mapped_column(String(255))

    def set_password(self, raw: str) -> None:
        self.password_hash = generate_password_hash(raw)

    def check_password(self, raw: str) -> bool:
        return check_password_hash(self.password_hash, raw)


class Staff(db.Model):
    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(100))
    title: Mapped[str] = mapped_column(String(100), default="")
    color: Mapped[str] = mapped_column(String(7), default="#0d9488")
    active: Mapped[bool] = mapped_column(default=True)

    hours: Mapped[list[WorkingHours]] = relationship(cascade="all, delete-orphan")

    def to_dict(self) -> dict:
        return {"id": self.id, "name": self.name, "title": self.title, "color": self.color}


class WorkingHours(db.Model):
    id: Mapped[int] = mapped_column(primary_key=True)
    staff_id: Mapped[int] = mapped_column(ForeignKey("staff.id", ondelete="CASCADE"), index=True)
    weekday: Mapped[int]  # 0 = Monday
    start: Mapped[time]
    end: Mapped[time]

    __table_args__ = (
        CheckConstraint("weekday BETWEEN 0 AND 6", name="ck_weekday"),
        CheckConstraint('start < "end"', name="ck_hours_order"),
    )


class Service(db.Model):
    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(120))
    description: Mapped[str] = mapped_column(String(300), default="")
    duration_min: Mapped[int]
    price: Mapped[Decimal] = mapped_column(Numeric(10, 2))
    category: Mapped[str] = mapped_column(String(60), default="General")
    active: Mapped[bool] = mapped_column(default=True)

    staff: Mapped[list[Staff]] = relationship(secondary=service_staff)

    __table_args__ = (CheckConstraint("duration_min BETWEEN 5 AND 480", name="ck_duration"),)

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "name": self.name,
            "description": self.description,
            "duration_min": self.duration_min,
            "price": f"{self.price:.2f}",
            "category": self.category,
            "staff_ids": [s.id for s in self.staff if s.active],
        }


class Booking(db.Model):
    id: Mapped[int] = mapped_column(primary_key=True)
    reference: Mapped[str] = mapped_column(String(12), unique=True)
    service_id: Mapped[int] = mapped_column(ForeignKey("service.id"))
    staff_id: Mapped[int] = mapped_column(ForeignKey("staff.id"), index=True)
    starts_at: Mapped[datetime]  # stored as naive UTC
    ends_at: Mapped[datetime]
    status: Mapped[str] = mapped_column(String(12), default="confirmed")  # confirmed | cancelled
    customer_name: Mapped[str] = mapped_column(String(120))
    customer_email: Mapped[str] = mapped_column(String(255))
    customer_phone: Mapped[str] = mapped_column(String(32))
    notes: Mapped[str] = mapped_column(String(500), default="")
    price: Mapped[Decimal] = mapped_column(Numeric(10, 2))
    manage_token_hash: Mapped[str] = mapped_column(String(64), unique=True)
    created_at: Mapped[datetime] = mapped_column(default=lambda: utcnow().replace(tzinfo=None))

    service: Mapped[Service] = relationship()
    staff: Mapped[Staff] = relationship()

    __table_args__ = (Index("ix_booking_staff_time", "staff_id", "starts_at", "ends_at"),)

    @staticmethod
    def new_token() -> tuple[str, str]:
        """Returns (raw token for the customer's link, hash stored in the DB)."""
        raw = secrets.token_urlsafe(24)
        return raw, hash_token(raw)

    @staticmethod
    def new_reference() -> str:
        alphabet = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789"  # no 0/O/1/I confusion
        return "BK-" + "".join(secrets.choice(alphabet) for _ in range(6))

    def to_dict(self, private: bool = False) -> dict:
        data = {
            "reference": self.reference,
            "status": self.status,
            "service": {
                "id": self.service.id,
                "name": self.service.name,
                "duration_min": self.service.duration_min,
            },
            "staff": self.staff.to_dict(),
            "starts_at": self.starts_at.replace(tzinfo=UTC).isoformat(),
            "ends_at": self.ends_at.replace(tzinfo=UTC).isoformat(),
            "price": f"{self.price:.2f}",
            "customer_name": self.customer_name,
        }
        if private:
            data.update(
                id=self.id,
                customer_email=self.customer_email,
                customer_phone=self.customer_phone,
                notes=self.notes,
            )
        return data


class Notification(db.Model):
    """Outbox: emails are queued in the same transaction as the booking, then sent by a worker."""

    id: Mapped[int] = mapped_column(primary_key=True)
    booking_id: Mapped[int] = mapped_column(
        ForeignKey("booking.id", ondelete="CASCADE"), index=True
    )
    kind: Mapped[str] = mapped_column(String(20))  # confirmation | reminder | cancellation
    to: Mapped[str] = mapped_column(String(255))
    subject: Mapped[str] = mapped_column(String(200))
    body: Mapped[str] = mapped_column(Text)
    send_after: Mapped[datetime]
    sent_at: Mapped[datetime | None] = mapped_column(nullable=True)
    cancelled: Mapped[bool] = mapped_column(default=False)
