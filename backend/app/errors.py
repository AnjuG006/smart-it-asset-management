"""One error shape for the whole API:

{"success": false, "error": {"code": "...", "message": "...", "details": [...]}}
"""
import logging

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from sqlalchemy.exc import IntegrityError
from starlette.exceptions import HTTPException as StarletteHTTPException

log = logging.getLogger("app")


class APIError(Exception):
    def __init__(self, status: int, code: str, message: str, details: list | None = None):
        self.status, self.code, self.message, self.details = status, code, message, details or []


def not_found(resource: str, resource_id: int) -> APIError:
    return APIError(404, "not_found", f"{resource} with id {resource_id} was not found.")


def conflict(message: str, field: str | None = None) -> APIError:
    details = [{"field": field, "message": message}] if field else []
    return APIError(409, "conflict", message, details)


def invalid(message: str, field: str) -> APIError:
    """A business rule failed on a specific field."""
    return APIError(422, "validation_error", message, [{"field": field, "message": message}])


def _response(status: int, code: str, message: str, details: list | None = None) -> JSONResponse:
    body = {"success": False, "error": {"code": code, "message": message, "details": details or []}}
    return JSONResponse(status_code=status, content=body)


# Database constraints are the last line of defence (e.g. two requests racing).
CONSTRAINT_MESSAGES = {
    "uq_employees_employee_id": ("employee_id", "This Employee ID is already in use."),
    "uq_employees_email": ("email", "This email address is already in use."),
    "uq_assets_asset_code": ("asset_code", "This Asset ID is already in use."),
    "uq_assets_serial_number": ("serial_number", "This serial number is already registered."),
}


def register_error_handlers(app: FastAPI) -> None:
    @app.exception_handler(APIError)
    async def api_error(_: Request, exc: APIError):
        return _response(exc.status, exc.code, exc.message, exc.details)

    @app.exception_handler(RequestValidationError)
    async def validation_error(_: Request, exc: RequestValidationError):
        details = []
        for err in exc.errors():
            location = [str(p) for p in err["loc"] if p not in ("body", "query", "path")]
            details.append({
                "field": ".".join(location) or None,
                "message": err["msg"].removeprefix("Value error, "),
            })
        message = "; ".join(
            f"{d['field']}: {d['message']}" if d["field"] else d["message"] for d in details
        )
        return _response(422, "validation_error", message, details)

    @app.exception_handler(IntegrityError)
    async def integrity_error(_: Request, exc: IntegrityError):
        name = getattr(getattr(exc.orig, "diag", None), "constraint_name", None)
        if name in CONSTRAINT_MESSAGES:
            field, message = CONSTRAINT_MESSAGES[name]
            return _response(409, "conflict", message, [{"field": field, "message": message}])
        log.warning("Integrity error: %s", exc.orig)
        return _response(409, "conflict", "The change conflicts with existing data.")

    @app.exception_handler(StarletteHTTPException)
    async def http_error(_: Request, exc: StarletteHTTPException):
        code = "not_found" if exc.status_code == 404 else "http_error"
        return _response(exc.status_code, code, str(exc.detail))

    @app.exception_handler(Exception)
    async def unexpected_error(_: Request, exc: Exception):
        log.exception("Unhandled error", exc_info=exc)
        return _response(500, "server_error", "Something went wrong on the server.")
