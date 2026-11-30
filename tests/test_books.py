"""Позитивные и негативные тесты Library API."""
import pytest
from app import upstream

# ============ ПОЗИТИВНЫЕ ============

def test_health_ok(client):
    """[POSITIVE] GET /health -> 200"""
    r = client.get("/health")
    assert r.status_code == 200 and r.json() == {"status": "ok"}


def test_list_books_ok(client):
    """[POSITIVE] LIST: GET /books -> 200, структура пагинации"""
    r = client.get("/books")
    body = r.json()
    assert r.status_code == 200
    assert body["total"] == 6 and len(body["items"]) == 6
    assert {"id", "title", "author", "year", "genre", "available"} <= body["items"][0].keys()


def test_list_pagination(client):
    """[POSITIVE] LIST: limit/offset"""
    body = client.get("/books?limit=2&offset=2").json()
    assert [b["id"] for b in body["items"]] == [3, 4]
    assert body["total"] == 6


def test_list_filter_author(client):
    """[POSITIVE] LIST: фильтр по автору"""
    body = client.get("/books?author=булгаков").json()
    assert body["total"] == 2


def test_list_filter_available(client):
    """[POSITIVE] LIST: фильтр available=false"""
    body = client.get("/books?available=false").json()
    assert all(not b["available"] for b in body["items"]) and body["total"] == 2


def test_list_filter_empty_result(client):
    """[POSITIVE] LIST: пустой результат — 200 и пустой список, не 404"""
    r = client.get("/books?author=nobody")
    assert r.status_code == 200 and r.json()["items"] == []


def test_detail_ok(client):
    """[POSITIVE] DETAIL: GET /books/1 -> 200"""
    r = client.get("/books/1")
    assert r.status_code == 200
    assert r.json()["title"] == "Мастер и Маргарита"


def test_create_book_ok(client):
    """[POSITIVE] POST /books -> 201 и книга доступна по DETAIL"""
    r = client.post("/books", json={"title": "Тест", "author": "Автор", "year": 2020})
    assert r.status_code == 201
    new_id = r.json()["id"]
    assert client.get(f"/books/{new_id}").status_code == 200


def test_delete_book_ok(client):
    """[POSITIVE] DELETE /books/1 -> 204, затем 404"""
    assert client.delete("/books/1").status_code == 204
    assert client.get("/books/1").status_code == 404


def test_cover_ok(client):
    """[POSITIVE] GET /books/1/cover -> 200 (внешний сервис доступен)"""
    r = client.get("/books/1/cover")
    assert r.status_code == 200 and r.json()["cover_url"].endswith("1.jpg")


# ============ НЕГАТИВНЫЕ ============

def test_detail_not_found_404(client):
    """[NEGATIVE] DETAIL: несуществующий id -> 404"""
    r = client.get("/books/9999")
    assert r.status_code == 404
    assert r.json()["error"]["code"] == "NOT_FOUND"


def test_detail_invalid_id_422(client):
    """[NEGATIVE] DETAIL: id не число -> 422"""
    r = client.get("/books/abc")
    assert r.status_code == 422
    assert r.json()["error"]["code"] == "VALIDATION_ERROR"


def test_unknown_route_404(client):
    """[NEGATIVE] Несуществующий URL -> 404 в едином формате"""
    r = client.get("/no-such-url")
    assert r.status_code == 404 and r.json()["error"]["code"] == "NOT_FOUND"


def test_method_not_allowed_405(client):
    """[NEGATIVE] PUT /books -> 405"""
    r = client.put("/books")
    assert r.status_code == 405
    assert r.json()["error"]["code"] == "METHOD_NOT_ALLOWED"


@pytest.mark.parametrize("params", ["limit=0", "limit=101", "offset=-1", "limit=abc"])
def test_list_bad_params_422(client, params):
    """[NEGATIVE] LIST: неверные limit/offset -> 422"""
    assert client.get(f"/books?{params}").status_code == 422


@pytest.mark.parametrize("payload", [
    {},
    {"title": "", "author": "A", "year": 2000},
    {"title": "T", "author": "A", "year": 5},
    {"title": "T", "author": "A", "year": "abc"},
    {"title": "T"},
])
def test_create_invalid_422(client, payload):
    """[NEGATIVE] POST /books: невалидное тело -> 422 с details"""
    r = client.post("/books", json=payload)
    assert r.status_code == 422
    assert r.json()["error"]["details"]


def test_delete_not_found_404(client):
    """[NEGATIVE] DELETE несуществующей книги -> 404"""
    assert client.delete("/books/9999").status_code == 404


def test_cover_book_not_found_404(client):
    """[NEGATIVE] Обложка несуществующей книги -> 404"""
    assert client.get("/books/9999/cover").status_code == 404


# ============ СЕРВЕРНЫЕ ОШИБКИ ============

def test_cover_upstream_error_502(client, monkeypatch):
    """[SERVER ERROR] Внешний сервис упал -> 502 Bad Gateway"""
    def boom(_): raise upstream.UpstreamError()
    monkeypatch.setattr(upstream, "fetch_cover", boom)
    r = client.get("/books/1/cover")
    assert r.status_code == 502 and r.json()["error"]["code"] == "BAD_GATEWAY"


def test_cover_upstream_timeout_504(client, monkeypatch):
    """[SERVER ERROR] Внешний сервис не ответил -> 504 Gateway Timeout"""
    def slow(_): raise upstream.UpstreamTimeout()
    monkeypatch.setattr(upstream, "fetch_cover", slow)
    r = client.get("/books/1/cover")
    assert r.status_code == 504 and r.json()["error"]["code"] == "UPSTREAM_TIMEOUT"


def test_unhandled_exception_500(client):
    """[SERVER ERROR] Необработанное исключение -> 500 без утечки стека"""
    r = client.get("/debug/crash")
    assert r.status_code == 500
    body = r.json()
    assert body["error"]["code"] == "INTERNAL_ERROR"
    assert "boom" not in r.text and "Traceback" not in r.text
