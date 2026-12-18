from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse


class AppError(Exception):
    http_status: int = 500
    code: str = "INTERNAL_ERROR"

    def __init__(self, message: str, details: list[dict] | None = None):
        super().__init__(message)
        self.message = message
        self.details = details


class NotFoundError(AppError):
    http_status = 404
    code = "NOT_FOUND"


class ForbiddenError(AppError):
    http_status = 403
    code = "FORBIDDEN"


class AiDisabledError(AppError):
    http_status = 403
    code = "AI_DISABLED"


class ConflictError(AppError):
    http_status = 409
    code = "CONFLICT"


class InvalidStatusError(AppError):
    http_status = 409
    code = "INVALID_STATUS"


class NotAuthenticatedError(AppError):
    http_status = 401
    code = "NOT_AUTHENTICATED"


class InvalidCredentialsError(AppError):
    http_status = 401
    code = "INVALID_CREDENTIALS"


def _error_body(code: str, message: str, details: list[dict] | None = None) -> dict:
    body: dict = {"code": code, "message": message}
    if details:
        body["details"] = details
    return {"error": body}


def register_error_handlers(app: FastAPI) -> None:
    @app.exception_handler(AppError)
    async def _app_error_handler(_: Request, exc: AppError) -> JSONResponse:
        return JSONResponse(
            status_code=exc.http_status,
            content=_error_body(exc.code, exc.message, exc.details),
        )

    @app.exception_handler(RequestValidationError)
    async def _validation_handler(_: Request, exc: RequestValidationError) -> JSONResponse:
        details = [
            {"field": ".".join(str(p) for p in e["loc"][1:]), "message": e["msg"]}
            for e in exc.errors()
        ]
        return JSONResponse(
            status_code=422,
            content=_error_body("VALIDATION_ERROR", "Invalid input.", details),
        )

    @app.exception_handler(Exception)
    async def _unexpected_handler(_: Request, exc: Exception) -> JSONResponse:
        return JSONResponse(
            status_code=500,
            content=_error_body("INTERNAL_ERROR", "An unexpected error occurred."),
        )
