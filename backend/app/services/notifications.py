"""Transactional emails via an outbox table: queued with the booking, sent by a worker."""

from __future__ import annotations

import logging
import smtplib
from datetime import UTC, timedelta
from email.message import EmailMessage

from flask import current_app
from sqlalchemy import select

from ..extensions import db
from ..models import Booking, Notification
from .availability import now_utc, tz

logger = logging.getLogger(__name__)


def _when(booking: Booking) -> str:
    local = booking.starts_at.replace(tzinfo=UTC).astimezone(tz())
    return local.strftime("%A %d %B %Y at %H:%M")


def _manage_link(token: str) -> str:
    return f"{current_app.config['PUBLIC_URL'].rstrip('/')}/manage/{token}"


def queue_for_new_booking(booking: Booking, token: str) -> None:
    biz = current_app.config["BUSINESS_NAME"]
    body = (
        f"Hi {booking.customer_name},\n\nYour {booking.service.name} with {booking.staff.name} is "
        f"confirmed for {_when(booking)}.\nReference: {booking.reference}\n\n"
        f"Need to change it? {_manage_link(token)}\n\nSee you soon,\n{biz}"
    )
    db.session.add(
        Notification(
            booking_id=booking.id,
            kind="confirmation",
            to=booking.customer_email,
            subject=f"Booking confirmed – {biz}",
            body=body,
            send_after=now_utc(),
        )
    )
    remind_at = booking.starts_at - timedelta(hours=24)
    if remind_at > now_utc():
        db.session.add(
            Notification(
                booking_id=booking.id,
                kind="reminder",
                to=booking.customer_email,
                subject=f"Reminder: your appointment tomorrow – {biz}",
                body=body.replace("is confirmed for", "is coming up on"),
                send_after=remind_at,
            )
        )


def queue_cancellation(booking: Booking) -> None:
    for n in db.session.scalars(
        select(Notification).where(
            Notification.booking_id == booking.id, Notification.sent_at.is_(None)
        )
    ):
        n.cancelled = True  # don't remind people about cancelled appointments
    biz = current_app.config["BUSINESS_NAME"]
    db.session.add(
        Notification(
            booking_id=booking.id,
            kind="cancellation",
            to=booking.customer_email,
            subject=f"Booking cancelled – {biz}",
            send_after=now_utc(),
            body=f"Hi {booking.customer_name},\n\nYour appointment on {_when(booking)} "
            f"({booking.reference}) has been cancelled.\n\n{biz}",
        )
    )


def send_due(limit: int = 100) -> int:
    cfg = current_app.config
    due = db.session.scalars(
        select(Notification)
        .where(
            Notification.sent_at.is_(None),
            Notification.cancelled.is_(False),
            Notification.send_after <= now_utc(),
        )
        .order_by(Notification.send_after)
        .limit(limit)
    ).all()
    for n in due:
        if cfg["SMTP_HOST"]:
            msg = EmailMessage()
            msg["From"], msg["To"], msg["Subject"] = cfg["MAIL_FROM"], n.to, n.subject
            msg.set_content(n.body)
            with smtplib.SMTP(cfg["SMTP_HOST"], cfg["SMTP_PORT"], timeout=20) as smtp:
                smtp.starttls()
                if cfg["SMTP_USER"]:
                    smtp.login(cfg["SMTP_USER"], cfg["SMTP_PASSWORD"])
                smtp.send_message(msg)
        else:
            logger.info("Email (no SMTP configured) to=%s subject=%s", n.to, n.subject)
        n.sent_at = now_utc()
        db.session.commit()  # commit per message: a crash never re-sends delivered mail
    return len(due)
