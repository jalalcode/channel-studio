"""Unified API envelope: {success, data, error, message}."""
from typing import Any, Generic, TypeVar

from fastapi import FastAPI, HTTPException, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from pydantic import BaseModel
from starlette.exceptions import HTTPException as StarletteHTTPException

T = TypeVar("T")


class ApiResponse(BaseModel, Generic[T]):
    success: bool
    data: T | None = None
    error: str | None = None
    message: str | None = None


def ok(data: Any = None, message: str | None = None) -> dict:
    return {"success": True, "data": data, "error": None, "message": message}


def fail(error: str, message: str | None = None, status_code: int = 400) -> JSONResponse:
    return JSONResponse(
        status_code=status_code,
        content={"success": False, "data": None, "error": error, "message": message or error},
    )


class AppError(HTTPException):
    """Raise with a short error code and an Arabic message for the UI."""

    def __init__(self, error: str, message: str, status_code: int = 400):
        super().__init__(status_code=status_code, detail={"error": error, "message": message})


def install_handlers(app: FastAPI) -> None:
    @app.exception_handler(StarletteHTTPException)
    async def _http(_: Request, exc: StarletteHTTPException):
        if isinstance(exc.detail, dict):
            return fail(exc.detail.get("error", "error"), exc.detail.get("message"), exc.status_code)
        return fail("http_error", str(exc.detail), exc.status_code)

    @app.exception_handler(RequestValidationError)
    async def _validation(_: Request, exc: RequestValidationError):
        return fail("validation_error", "البيانات المرسلة غير صحيحة", 422)
