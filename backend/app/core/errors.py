"""One error shape for the whole API: {"error": {"code", "message", "details"}}."""
import logging
import traceback

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from sqlalchemy.exc import SQLAlchemyError
from starlette.exceptions import HTTPException

logger = logging.getLogger("formfiller")


class AppError(Exception):
    def __init__(self, status: int, code: str, message: str, details=None):
        super().__init__(message)
        self.status, self.code, self.message, self.details = status, code, message, details


class ModelNotReadyError(AppError):
    def __init__(self, message: str):
        super().__init__(503, "model_not_ready", message)


def error_body(code: str, message: str, details=None) -> dict:
    return {"error": {"code": code, "message": message, "details": details}}


def error_response(status: int, code: str, message: str, details=None) -> JSONResponse:
    return JSONResponse(error_body(code, message, details), status_code=status)


def log_exception(context: str, exc: Exception) -> None:
    """Log type and stack only. Exception messages can contain user data."""
    frames = "".join(traceback.format_tb(exc.__traceback__))
    logger.error("%s: %s\n%s", context, type(exc).__name__, frames)


def register_error_handlers(app: FastAPI) -> None:
    @app.exception_handler(AppError)
    async def app_error(_: Request, exc: AppError):
        return error_response(exc.status, exc.code, exc.message, exc.details)

    @app.exception_handler(RequestValidationError)
    async def validation_error(_: Request, exc: RequestValidationError):
        # Submitted values are intentionally not echoed back.
        details = [
            {"field": str(e["loc"][-1]), "message": e["msg"].removeprefix("Value error, ")}
            for e in exc.errors()
        ]
        return error_response(422, "validation_error", "Some values are invalid.", details)

    @app.exception_handler(HTTPException)
    async def http_error(_: Request, exc: HTTPException):
        return error_response(exc.status_code, "http_error", str(exc.detail))

    @app.exception_handler(SQLAlchemyError)
    async def database_error(_: Request, exc: SQLAlchemyError):
        log_exception("database error", exc)
        return error_response(503, "database_error", "The database is unavailable. Please try again.")

    @app.exception_handler(Exception)
    async def unexpected(_: Request, exc: Exception):
        log_exception("unhandled error", exc)
        return error_response(500, "internal_error", "Something went wrong on the server.")
