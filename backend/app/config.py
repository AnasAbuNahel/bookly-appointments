import os
from datetime import timedelta


class Config:
    ENV = os.environ.get("FLASK_ENV", "production")
    DEBUG = ENV == "development"
    SECRET_KEY = os.environ.get("SECRET_KEY", "")
    JWT_SECRET_KEY = os.environ.get("JWT_SECRET_KEY", "")
    SQLALCHEMY_DATABASE_URI = os.environ.get("DATABASE_URL", "sqlite:///bookly.db")
    SQLALCHEMY_ENGINE_OPTIONS = {"pool_pre_ping": True}

    JWT_TOKEN_LOCATION = ["cookies"]
    JWT_COOKIE_SECURE = os.environ.get("JWT_COOKIE_SECURE", str(ENV != "development")) == "True"
    JWT_COOKIE_SAMESITE = "Lax"
    JWT_COOKIE_CSRF_PROTECT = True
    JWT_ACCESS_TOKEN_EXPIRES = timedelta(hours=8)

    RATELIMIT_STORAGE_URI = os.environ.get("RATELIMIT_STORAGE_URI", "memory://")
    RATELIMIT_HEADERS_ENABLED = True

    BUSINESS_NAME = os.environ.get("BUSINESS_NAME", "Glow Clinic")
    BUSINESS_TZ = os.environ.get("BUSINESS_TZ", "Asia/Dubai")
    PUBLIC_URL = os.environ.get("PUBLIC_URL", "http://localhost:5176")
    SLOT_STEP_MIN = 15
    MIN_LEAD_MIN = 60  # earliest bookable slot is 1h from now
    MAX_DAYS_AHEAD = 60
    CANCEL_CUTOFF_HOURS = 2

    SMTP_HOST = os.environ.get("SMTP_HOST", "")
    SMTP_PORT = int(os.environ.get("SMTP_PORT", "587"))
    SMTP_USER = os.environ.get("SMTP_USER", "")
    SMTP_PASSWORD = os.environ.get("SMTP_PASSWORD", "")
    MAIL_FROM = os.environ.get("MAIL_FROM", "bookings@example.com")


class TestConfig(Config):
    ENV = "testing"
    TESTING = True
    SECRET_KEY = "test"
    JWT_SECRET_KEY = "test-jwt-secret-that-is-long-enough-for-hs256"
    SQLALCHEMY_DATABASE_URI = os.environ.get("TEST_DATABASE_URL", "sqlite:///:memory:")
    JWT_COOKIE_SECURE = False
    RATELIMIT_ENABLED = False
    BUSINESS_TZ = "UTC"
