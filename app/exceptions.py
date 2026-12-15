from fastapi import Request
from fastapi.responses import JSONResponse


class AppError(Exception):
    """base class for our own errors - each one knows its status code"""
    status_code = 400

    def __init__(self, message: str):
        self.message = message
        super().__init__(message)


class NotFoundError(AppError):
    status_code = 404


class DuplicateError(AppError):
    status_code = 409


async def app_error_handler(request: Request, exc: AppError) -> JSONResponse:
    """turns NotFoundError / DuplicateError into the same JSON shape"""
    return JSONResponse(
        status_code=exc.status_code,
        content={
            "error": exc.__class__.__name__,
            "message": exc.message,
            "status_code": exc.status_code,
        },
    )
