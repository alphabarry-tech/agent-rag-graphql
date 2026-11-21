from fastapi import FastAPI, Request, status
from fastapi.responses import JSONResponse

from app.domain.exceptions import (
    DocumentAlreadyExistsError,
    DocumentArchivedError,
    DocumentNotFoundError,
    DomainError,
    InvalidDocumentError,
)

STATUS_CODE: dict[type[Exception], int] = {
    DocumentNotFoundError: status.HTTP_404_NOT_FOUND,
    DocumentAlreadyExistsError: status.HTTP_409_CONFLICT,
    DocumentArchivedError: status.HTTP_409_CONFLICT,
    InvalidDocumentError: status.HTTP_422_UNPROCESSABLE_CONTENT,
}


async def handle_domain_error(request: Request, exc: Exception) -> JSONResponse:
    status_code = STATUS_CODE.get(type(exc), status.HTTP_400_BAD_REQUEST)
    return JSONResponse(status_code=status_code, content={"detail": str(exc)})


def register_error_handlers(app: FastAPI) -> None:
    app.add_exception_handler(DomainError, handle_domain_error)
