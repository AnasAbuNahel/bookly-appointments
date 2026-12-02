<div align="center">

# 📅 Bookly

**Online appointment booking for clinics, salons and studios. Customers book in under a minute; staff see their day at a glance.**

Flask REST API + React/TypeScript, time-zone aware, with no double bookings.

![CI](https://github.com/AnasAbuNahel/bookly-appointments/actions/workflows/ci.yml/badge.svg)
![Python](https://img.shields.io/badge/Python-3.12-3776AB?logo=python&logoColor=white)
![Flask](https://img.shields.io/badge/Flask-3.1-000000?logo=flask&logoColor=white)
![React](https://img.shields.io/badge/React-18-61DAFB?logo=react&logoColor=white)
![TypeScript](https://img.shields.io/badge/TypeScript-5-3178C6?logo=typescript&logoColor=white)
![PostgreSQL](https://img.shields.io/badge/PostgreSQL-16-4169E1?logo=postgresql&logoColor=white)
![License](https://img.shields.io/badge/license-MIT-green)

<img src="docs/screenshots/slots.png" alt="Choosing a date and time in Bookly" width="900">

</div>

---

## ✨ Features

**For customers**
- 4-step booking wizard: **service › professional (or "any") › date & time › details**, with a live summary card.
- Real availability: slots come from staff working hours minus existing bookings, grouped into morning, afternoon and evening.
- Instant confirmation with a reference number, an **"Add to calendar" (.ics)** file and a **private manage link** to view or cancel the booking.
- Fully responsive. Times are always shown in the **business's time zone**, even when the customer is abroad.

**For the business**
- **Day agenda**: a timeline with one column per staff member; click a booking for contact details and notes, or to cancel it.
- KPIs: today's bookings, upcoming bookings, revenue this week, cancellation rate, most booked services.
- **Email notifications** through an outbox: confirmation right away, a reminder 24 hours before, and a cancellation notice (pending reminders are withdrawn automatically).
- "Any professional" bookings go to the **least busy** free staff member, which spreads work fairly.

## 🧠 How double bookings are prevented

```
POST /api/bookings
  ├─ validate input (Pydantic)            → 422 on bad email / phone / time zone
  ├─ BEGIN
  ├─ SELECT staff … FOR UPDATE            → serialises concurrent requests for the same person
  ├─ slot must be on the generated grid   → can't book 09:07, outside hours, or in the past
  ├─ overlap check vs confirmed bookings  → 409 "no longer available"
  ├─ INSERT booking + queue emails (outbox, same transaction)
  └─ COMMIT
```

A test fires **4 simultaneous requests for the same slot against PostgreSQL**. Exactly one succeeds and the other three get `409` (it runs in CI).

## 🔐 Security & privacy

| Concern | How it's handled |
|---|---|
| Booking links | Customers get a random 192-bit token. **Only its SHA-256 hash is stored**, so a database leak can't be used to manage bookings. `Referrer-Policy: no-referrer` keeps the token out of referrer headers. |
| Public API abuse | Rate limits: 10 bookings/min and 50/day per IP; availability 120/min. |
| Staff area | JWT in an **httpOnly cookie** + **CSRF token** on every write (tested). Login errors are the same for wrong email or wrong password. |
| Data exposure | The public booking payload omits email and phone; only staff endpoints return them. |
| Input validation | Pydantic schemas (email, phone pattern, length limits, HTML characters rejected in names), plus DB `CHECK` constraints on durations and working hours. |
| Late cancellations | Customers can't cancel within the cut-off window (2 hours by default); staff still can. |
| Email delivery | Outbox pattern: emails are committed together with the booking, and the worker marks each one sent individually, so a crash never sends duplicates. |

## 🧪 Tests

```bash
cd backend
pytest                                              # SQLite
TEST_DATABASE_URL=postgresql+psycopg://… pytest     # + concurrency test on PostgreSQL
cd ../frontend && npm test                          # time-zone formatting & .ics generation
```

19 backend tests cover slot generation (working hours, 15-minute grid, days off, lead time), overlap rules per staff member, "any professional" assignment, validation, token-based manage and cancel, the cancellation cut-off, the email outbox, the admin agenda and stats, CSRF and the concurrent double-booking race.

## 🖼️ Screenshots

| Choose a service | Your details | Confirmed |
|---|---|---|
| ![Services](docs/screenshots/services.png) | ![Details](docs/screenshots/details.png) | ![Confirmed](docs/screenshots/confirmed.png) |

| Staff agenda | Manage booking | Mobile |
|---|---|---|
| ![Admin](docs/screenshots/admin.png) | ![Manage](docs/screenshots/manage.png) | ![Mobile](docs/screenshots/mobile.png) |

## 🚀 Getting started

### Docker

```bash
docker compose up --build
docker compose exec backend flask --app wsgi seed
```

Booking site: **http://localhost:8083** · Staff area: **http://localhost:8083/admin** (`admin@bookly.dev` / `Admin12345!`)

Compose also starts a **mailer** worker that sends queued emails every minute. Set the `SMTP_*` variables to send real email; without them the emails are written to the log.

### Local development

```bash
cd backend
python -m venv .venv && source .venv/bin/activate
pip install -r requirements-dev.txt
FLASK_ENV=development flask --app wsgi seed
FLASK_ENV=development flask --app wsgi run           # http://localhost:5000
```

```bash
cd frontend && npm install && npm run dev            # http://localhost:5176
```

### Configuration

| Variable | Purpose |
|---|---|
| `BUSINESS_NAME`, `BUSINESS_TZ` | Branding and the time zone used for slots and display (e.g. `Asia/Dubai`). |
| `PUBLIC_URL` | Used to build the manage links in emails. |
| `SMTP_HOST`, `SMTP_PORT`, `SMTP_USER`, `SMTP_PASSWORD`, `MAIL_FROM` | Outgoing email. |
| `DATABASE_URL`, `RATELIMIT_STORAGE_URI` | PostgreSQL and Redis in production. |

## 📡 API overview

| Endpoint | Description |
|---|---|
| `GET /api/business` · `GET /api/services` | Branding, services and staff |
| `GET /api/availability?service_id=&date=&staff_id=` | Bookable slots (UTC ISO, with the staff who can take each one) |
| `POST /api/bookings` | Create a booking, returns the reference and manage token |
| `GET /api/bookings/manage/:token` · `POST …/cancel` | Customer self-service |
| `POST /api/admin/login` · `GET /api/admin/agenda?date=` · `GET /api/admin/stats` | Staff area |
| `POST /api/admin/bookings/:id/cancel` · `PATCH /api/admin/services/:id` | Staff actions |

---

<div align="center">

Built by **[Anas Abu Nahel](https://github.com/AnasAbuNahel)**, Full-Stack Developer (React · Django · Flask).
Need online booking for your clinic or salon? Let's talk.

</div>
