from flask import current_app, jsonify, request
from werkzeug.exceptions import HTTPException


class APIError(Exception):
    def __init__(self, code: str, message: str, status: int, details: dict | None = None):
        super().__init__(message)
        self.code = code
        self.message = message
        self.status = status
        self.details = details or {}


def error_response(code: str, message: str, status: int, details: dict | None = None):
    return jsonify({"error": {"code": code, "message": message, "details": details or {}}}), status


def register_error_handlers(app):
    @app.errorhandler(APIError)
    def handle_api_error(error):
        if not request.path.startswith("/api/"):
            current_app.logger.error("APIError raised outside /api/: %s", error)
            return "Internal Server Error", 500
        return error_response(error.code, error.message, error.status, error.details)

    @app.errorhandler(HTTPException)
    def handle_http_error(error):
        if not request.path.startswith("/api/"):
            return error
        status = error.code or 500
        known_codes = {400: "bad_request", 401: "unauthorized", 403: "forbidden", 404: "not_found", 409: "conflict"}
        code = known_codes.get(status, "http_error")
        return error_response(code, error.description, status)

    @app.errorhandler(Exception)
    def handle_unexpected_error(error):
        if not request.path.startswith("/api/"):
            raise error
        current_app.logger.exception("Unhandled API error")
        return error_response("internal_error", "An unexpected error occurred", 500)
