import random
from datetime import UTC, datetime, time, timedelta
from decimal import Decimal
from zoneinfo import ZoneInfo

from flask import current_app

from .extensions import db
from .models import Admin, Booking, Service, Staff, WorkingHours

STAFF = [
    ("Dr. Maya Saleh", "Dermatologist", "#0d9488"),
    ("Rania Odeh", "Senior Therapist", "#db2777"),
    ("Karim Nasser", "Hair Stylist", "#7c3aed"),
]
SERVICES = [
    (
        "Skin consultation",
        "Dermatology",
        30,
        "60.00",
        [0],
        "Assessment and a personalised skincare plan.",
    ),
    (
        "Laser treatment",
        "Dermatology",
        60,
        "180.00",
        [0],
        "Advanced laser session for pigmentation and tone.",
    ),
    ("Hydrafacial", "Facials", 45, "95.00", [0, 1], "Deep cleanse, exfoliation and hydration."),
    ("Relaxing massage", "Body", 60, "80.00", [1], "Full-body massage to release tension."),
    ("Haircut & styling", "Hair", 45, "40.00", [2], "Wash, precision cut and blow-dry."),
    ("Hair colour", "Hair", 120, "150.00", [2], "Full colour or balayage with toner."),
]


def seed() -> None:
    if db.session.query(Staff).count():
        return
    staff = [Staff(name=n, title=t, color=c) for n, t, c in STAFF]
    db.session.add_all(staff)
    db.session.flush()
    for i, s in enumerate(staff):
        for weekday in range(0, 6):  # Mon–Sat
            if weekday == (4 + i) % 6:  # each person has one weekday off
                continue
            db.session.add(
                WorkingHours(staff_id=s.id, weekday=weekday, start=time(9), end=time(13))
            )
            db.session.add(
                WorkingHours(staff_id=s.id, weekday=weekday, start=time(14), end=time(19))
            )
    for name, cat, mins, price, who, desc in SERVICES:
        db.session.add(
            Service(
                name=name,
                category=cat,
                duration_min=mins,
                price=Decimal(price),
                description=desc,
                staff=[staff[i] for i in who],
            )
        )
    admin = Admin(email="admin@bookly.dev")
    admin.set_password("Admin12345!")
    db.session.add(admin)
    db.session.commit()
    _sample_bookings()


CUSTOMERS = [
    "Layla Hassan",
    "Omar Farouk",
    "Noor Khalid",
    "Yousef Amin",
    "Hana Saeed",
    "Ali Rahman",
]


def _sample_bookings() -> None:
    """A few realistic bookings over the next days so the admin agenda isn't empty."""
    rng = random.Random(7)  # noqa: S311 - demo data
    zone = ZoneInfo(current_app.config["BUSINESS_TZ"])
    today = datetime.now(zone).date()
    for offset in range(0, 4):
        day = today + timedelta(days=offset)
        for svc in db.session.query(Service).all():
            if rng.random() < 0.45:
                continue
            for member in svc.staff:
                hour = rng.choice([9, 10, 11, 14, 15, 16, 17])
                start = (
                    datetime.combine(day, time(hour), tzinfo=zone)
                    .astimezone(UTC)
                    .replace(tzinfo=None)
                )
                end = start + timedelta(minutes=svc.duration_min)
                clash = (
                    db.session.query(Booking)
                    .filter(
                        Booking.staff_id == member.id,
                        Booking.starts_at < end,
                        Booking.ends_at > start,
                    )
                    .first()
                )
                works = any(h.weekday == day.weekday() for h in member.hours)
                if clash or not works:
                    continue
                name = rng.choice(CUSTOMERS)
                _token, token_hash = Booking.new_token()
                db.session.add(
                    Booking(
                        reference=Booking.new_reference(),
                        service=svc,
                        staff=member,
                        starts_at=start,
                        ends_at=end,
                        customer_name=name,
                        price=svc.price,
                        manage_token_hash=token_hash,
                        customer_email=f"{name.split()[0].lower()}@example.com",
                        customer_phone="+971 50 000 0000",
                    )
                )
                db.session.flush()
    db.session.commit()
