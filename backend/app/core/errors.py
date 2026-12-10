"""Uniform error response shape for the whole API: a single AppError
exception that any route/service can raise, plus handlers (registered in
app.main) that turn it - and FastAPI's own RequestValidationError - into
the same {"error": {"code", "message", "fields"}} JSON body so the
frontend only has one shape to parse for every failure.

Belongs to: shared infrastructure (app/core), used by every module.
"""

from fastapi import Request, status
from fastapi.encoders import jsonable_encoder
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse


class AppError(Exception):
    """Raise anywhere in a route/service for a domain-level failure.

    `code` is a short machine-readable string the frontend switches on
    (e.g. "invalid_credentials", "email_taken"); `message` is a sentence
    safe to show a user; `fields` optionally maps a field name to a
    message, for forms that show errors under specific inputs.
    """

    def __init__(
        self,
        code: str,
        message: str,
        status_code: int = status.HTTP_400_BAD_REQUEST,
        fields: dict[str, str] | None = None,
        extra: dict | None = None,
    ) -> None:
        self.code = code
        self.message = message
        self.status_code = status_code
        self.fields = fields
        self.extra = extra or {}
        super().__init__(message)

    def body(self) -> dict:
        payload: dict = {"code": self.code, "message": self.message}
        if self.fields:
            payload["fields"] = self.fields
        payload.update(self.extra)
        return {"error": payload}


async def app_error_handler(_request: Request, exc: AppError) -> JSONResponse:
    return JSONResponse(status_code=exc.status_code, content=exc.body())


async def validation_error_handler(
    _request: Request, exc: RequestValidationError
) -> JSONResponse:
    """Turn Pydantic's error list into the same {field: message} shape."""
    fields: dict[str, str] = {}
    for err in exc.errors():
        loc = [part for part in err["loc"] if part != "body"]
        # Use just the leaf field name, not the full dotted path: a
        # discriminated union (e.g. register's role union) puts the
        # matched variant's tag in `loc` too (["patient", "full_name"]),
        # which would otherwise leak into the key as "patient.full_name"
        # instead of the flat {"full_name": "..."} shape the API promises.
        field_name = str(loc[-1]) if loc else "__root__"
        fields.setdefault(field_name, err["msg"])
    return JSONResponse(
        status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
        content=jsonable_encoder(
            {
                "error": {
                    "code": "validation_error",
                    "message": "One or more fields are invalid.",
                    "fields": fields,
                }
            }
        ),
    )


def register_error_handlers(app) -> None:
    """Call once from app.main to wire both handlers onto the FastAPI app."""
    app.add_exception_handler(AppError, app_error_handler)
    app.add_exception_handler(RequestValidationError, validation_error_handler)
