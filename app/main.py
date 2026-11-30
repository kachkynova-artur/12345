import logging
from typing import Optional

from fastapi import FastAPI, Query, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field
from starlette.exceptions import HTTPException as StarletteHTTPException

from . import upstream
from .data import BOOKS

log = logging.getLogger("library")

app = FastAPI(title="Library API", version="1.0.0",
              description="Учебный API книжной библиотеки: LIST / DETAIL / CREATE / DELETE + обработка ошибок.")


class AppError(Exception):
    def __init__(self, status: int, code: str, message: str):
        self.status, self.code, self.message = status, code, message


class BookIn(BaseModel):
    title: str = Field(min_length=1, max_length=200)
    author: str = Field(min_length=1, max_length=100)
    year: int = Field(ge=1000, le=2100)
    genre: str = "роман"


def err(status: int, code: str, message: str, details=None) -> JSONResponse:
    body = {"error": {"status": status, "code": code, "message": message}}
    if details is not None:
        body["error"]["details"] = details
    return JSONResponse(status_code=status, content=body)


# ---------- глобальная обработка ошибок ----------
@app.exception_handler(AppError)
async def app_error_handler(_: Request, exc: AppError):
    return err(exc.status, exc.code, exc.message)


@app.exception_handler(StarletteHTTPException)
async def http_error_handler(_: Request, exc: StarletteHTTPException):
    codes = {404: "NOT_FOUND", 405: "METHOD_NOT_ALLOWED"}
    return err(exc.status_code, codes.get(exc.status_code, "HTTP_ERROR"), str(exc.detail))


@app.exception_handler(RequestValidationError)
async def validation_handler(_: Request, exc: RequestValidationError):
    details = [{"field": ".".join(str(p) for p in e["loc"][1:]), "msg": e["msg"]} for e in exc.errors()]
    return err(422, "VALIDATION_ERROR", "Некорректные входные данные", details)


@app.exception_handler(Exception)
async def unhandled_handler(_: Request, exc: Exception):
    log.exception("Unhandled error")
    return err(500, "INTERNAL_ERROR", "Внутренняя ошибка сервера")


# ---------- эндпоинты ----------
@app.get("/health", tags=["system"])
def health():
    return {"status": "ok"}


@app.get("/books", tags=["books"], summary="LIST: список книг")
def list_books(
    author: Optional[str] = None,
    genre: Optional[str] = None,
    available: Optional[bool] = None,
    limit: int = Query(10, ge=1, le=100),
    offset: int = Query(0, ge=0),
):
    items = list(BOOKS.values())
    if author:
        items = [b for b in items if author.lower() in b["author"].lower()]
    if genre:
        items = [b for b in items if b["genre"] == genre]
    if available is not None:
        items = [b for b in items if b["available"] == available]
    return {"total": len(items), "limit": limit, "offset": offset, "items": items[offset:offset + limit]}


@app.get("/books/{book_id}", tags=["books"], summary="DETAIL: одна книга")
def get_book(book_id: int):
    book = BOOKS.get(book_id)
    if not book:
        raise AppError(404, "NOT_FOUND", f"Книга с id={book_id} не найдена")
    return book


@app.post("/books", status_code=201, tags=["books"], summary="Создать книгу")
def create_book(data: BookIn):
    new_id = max(BOOKS, default=0) + 1
    BOOKS[new_id] = {"id": new_id, **data.model_dump(), "available": True}
    return BOOKS[new_id]


@app.delete("/books/{book_id}", status_code=204, tags=["books"], summary="Удалить книгу")
def delete_book(book_id: int):
    if book_id not in BOOKS:
        raise AppError(404, "NOT_FOUND", f"Книга с id={book_id} не найдена")
    del BOOKS[book_id]


@app.get("/books/{book_id}/cover", tags=["books"], summary="Обложка (внешний сервис)")
def get_cover(book_id: int):
    if book_id not in BOOKS:
        raise AppError(404, "NOT_FOUND", f"Книга с id={book_id} не найдена")
    try:
        return upstream.fetch_cover(book_id)
    except upstream.UpstreamTimeout:
        raise AppError(504, "UPSTREAM_TIMEOUT", "Сервис обложек не ответил вовремя")
    except upstream.UpstreamError:
        raise AppError(502, "BAD_GATEWAY", "Сервис обложек вернул ошибку")


@app.get("/debug/crash", include_in_schema=False)
def crash():
    raise RuntimeError("boom")
