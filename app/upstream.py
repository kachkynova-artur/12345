"""Имитация внешнего сервиса (обложки книг). В тестах подменяется."""
class UpstreamError(Exception):
    pass

class UpstreamTimeout(Exception):
    pass

def fetch_cover(book_id: int) -> dict:
    return {"book_id": book_id, "cover_url": f"https://covers.example.com/{book_id}.jpg"}
