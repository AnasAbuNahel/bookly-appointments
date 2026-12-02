from flask import jsonify
from pydantic import ValidationError
from werkzeug.exceptions import HTTPException


class ApiError(Exception):
    def __init__(self, message: str, status: int = 400):
        super().__init__(message)
        self.message = message
        self.status = status


def register_error_handlers(app) -> None:
    @app.errorhandler(ApiError)
    def _api(err: ApiError):
        return jsonify(error=err.message), err.status

    @app.errorhandler(ValidationError)
    def _validation(err: ValidationError):
        first = err.errors()[0]
        field = ".".join(str(p) for p in first["loc"]) or "body"
        message = first["msg"].removeprefix("Value error, ")
        return jsonify(error=f"{field}: {message}"), 422

    @app.errorhandler(HTTPException)
    def _http(err: HTTPException):
        return jsonify(error=err.description), err.code

    @app.errorhandler(413)
    def _too_large(_err):
        return jsonify(error="File is too large."), 413
