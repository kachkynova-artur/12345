# Library API — API книжной библиотеки

Учебный REST API на **FastAPI**: LIST / DETAIL, создание и удаление, единый формат ошибок,
позитивные и негативные тесты (**pytest**), отчёт о тестах (**pytest-html**).

## Запуск

```bash
pip install -r requirements.txt
uvicorn app.main:app --reload          # http://127.0.0.1:8000/docs  (Swagger UI)
python -m pytest                       # тесты + docs/test_report.html
python make_screenshots.py             # скриншоты ответов -> docs/screenshots
```

## Эндпоинты

| Метод  | URL                    | Описание                                  | Коды |
|--------|------------------------|-------------------------------------------|------|
| GET    | `/health`              | проверка работоспособности                | 200 |
| GET    | `/books`               | **LIST**: фильтры `author`, `genre`, `available`, пагинация `limit`/`offset` | 200, 422 |
| GET    | `/books/{id}`          | **DETAIL**                                | 200, 404, 422 |
| POST   | `/books`               | создать книгу                             | 201, 422 |
| DELETE | `/books/{id}`          | удалить книгу                             | 204, 404 |
| GET    | `/books/{id}/cover`    | обложка из внешнего сервиса               | 200, 404, 502, 504 |

## Формат ошибок

Все ошибки возвращаются в одном формате:

```json
{"error": {"status": 404, "code": "NOT_FOUND", "message": "Книга с id=9999 не найдена", "details": null}}
```

| Код | `code`              | Когда |
|-----|---------------------|-------|
| 404 | `NOT_FOUND`         | нет книги / нет такого URL |
| 405 | `METHOD_NOT_ALLOWED`| неверный HTTP-метод |
| 422 | `VALIDATION_ERROR`  | неверные параметры или тело (+ `details` по полям) |
| 500 | `INTERNAL_ERROR`    | необработанное исключение (стек не отдаётся клиенту, логируется на сервере) |
| 502 | `BAD_GATEWAY`       | внешний сервис обложек вернул ошибку |
| 504 | `UPSTREAM_TIMEOUT`  | внешний сервис не ответил |

## Скриншоты

### LIST — `GET /books?limit=3`
![list](docs/screenshots/01_list.png)

### DETAIL — `GET /books/1`
![detail](docs/screenshots/02_detail.png)

### LIST с фильтрами
![filter](docs/screenshots/03_filter.png)

### Создание — 201
![create](docs/screenshots/04_create_201.png)

### Ошибка 404
![404](docs/screenshots/05_404.png)

### Ошибка 422 (валидация)
![422](docs/screenshots/06_422.png)

### Ошибка 502 (внешний сервис упал)
![502](docs/screenshots/07_502.png)

### Ошибка 504 (таймаут)
![504](docs/screenshots/08_504.png)

### Ошибка 500 (необработанное исключение)
![500](docs/screenshots/09_500.png)

## Тестирование

Всего **28 тестов** (`tests/test_books.py`), отчёт: [`docs/test_report.html`](docs/test_report.html)
(генерируется библиотекой `pytest-html`, содержит имя теста, описание, результат и время).

| Тип | Что проверяется | Кол-во |
|-----|-----------------|--------|
| POSITIVE | health, LIST, пагинация, фильтры, пустой результат, DETAIL, создание, удаление, обложка | 10 |
| NEGATIVE | 404 (книга, URL, delete, cover), 405, 422 (параметры, id, тело) | 15 |
| SERVER ERROR | 502, 504, 500 (внешний сервис подменяется через `monkeypatch`) | 3 |
