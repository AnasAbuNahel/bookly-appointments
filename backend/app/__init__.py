import logging

import click
from flask import Flask, jsonify

from .config import Config
from .errors import register_error_handlers
from .extensions import db, jwt, limiter


def create_app(config: type[Config] = Config) -> Flask:
    app = Flask(__name__)
    app.config.from_object(config)
    if not (app.debug or app.testing) and len(app.config["JWT_SECRET_KEY"]) < 32:
        raise RuntimeError("Set a JWT_SECRET_KEY of at least 32 characters.")
    app.config["JWT_SECRET_KEY"] = (
        app.config["JWT_SECRET_KEY"] or "dev-only-jwt-secret-change-me-please-123"
    )
    app.config["SECRET_KEY"] = app.config["SECRET_KEY"] or "dev-only"
    logging.basicConfig(level=logging.INFO)

    db.init_app(app)
    jwt.init_app(app)
    limiter.init_app(app)

    from . import admin, public

    app.register_blueprint(public.bp)
    app.register_blueprint(admin.bp)
    register_error_handlers(app)

    @jwt.unauthorized_loader
    def _unauth(_reason):
        return jsonify(error="Please sign in."), 401

    @jwt.invalid_token_loader
    @jwt.expired_token_loader
    def _invalid(*_args):
        return jsonify(error="Session expired. Please sign in again."), 401

    @app.get("/api/health")
    def health():
        return jsonify(status="ok")

    @app.after_request
    def headers(response):
        response.headers.setdefault("X-Content-Type-Options", "nosniff")
        response.headers.setdefault("X-Frame-Options", "DENY")
        response.headers.setdefault("Referrer-Policy", "no-referrer")  # manage links carry a token
        if not app.debug and not app.testing:
            response.headers.setdefault(
                "Strict-Transport-Security", "max-age=31536000; includeSubDomains"
            )
        return response

    @app.cli.command("seed")
    def seed_cmd():
        """Create demo staff, services, working hours and an admin account."""
        from .seed import seed

        seed()
        click.echo("Seeded. Admin: admin@bookly.dev / Admin12345!")

    @app.cli.command("send-emails")
    def send_emails_cmd():
        """Send due confirmation / reminder / cancellation emails (run every minute via cron)."""
        from .services.notifications import send_due

        click.echo(f"Sent {send_due()} email(s).")

    with app.app_context():
        db.create_all()
    return app
