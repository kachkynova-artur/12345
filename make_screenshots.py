"""Делает реальные запросы к API и рисует скриншоты ответов в docs/screenshots."""
import json
from PIL import Image, ImageDraw, ImageFont
from fastapi.testclient import TestClient
from app.main import app
from app import upstream

FONT = "/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf"
BOLD = "/usr/share/fonts/truetype/dejavu/DejaVuSansMono-Bold.ttf"
client = TestClient(app, raise_server_exceptions=False)


def render(name, method, url, resp):
    body = resp.text and json.dumps(resp.json(), ensure_ascii=False, indent=2) or "(пустое тело)"
    lines = body.split("\n")[:40]
    f, fb = ImageFont.truetype(FONT, 15), ImageFont.truetype(BOLD, 16)
    lh, pad = 21, 20
    w = max(900, int(max(len(l) for l in lines + [url]) * 9.2) + pad * 2)
    h = pad * 2 + 90 + lh * len(lines)
    img = Image.new("RGB", (w, h), "#1e1f26")
    d = ImageDraw.Draw(img)
    d.rectangle([0, 0, w, 34], fill="#2b2d38")
    for i, c in enumerate(["#ff5f57", "#febc2e", "#28c840"]):
        d.ellipse([14 + i * 22, 11, 26 + i * 22, 23], fill=c)
    d.text((100, 8), "Library API — ответ сервера", font=f, fill="#9aa0b4")
    y = 50
    d.text((pad, y), f"{method} {url}", font=fb, fill="#7aa2f7"); y += 28
    ok = resp.status_code < 400
    col = "#9ece6a" if ok else ("#e0af68" if resp.status_code < 500 else "#f7768e")
    d.text((pad, y), f"Status: {resp.status_code}   Content-Type: {resp.headers.get('content-type', '-')}", font=fb, fill=col); y += 34
    d.line([pad, y - 8, w - pad, y - 8], fill="#3b3e4d")
    for l in lines:
        d.text((pad, y), l, font=f, fill="#c0caf5"); y += lh
    img.save(f"docs/screenshots/{name}.png")
    print("saved", name, resp.status_code)


render("01_list", "GET", "/books?limit=3", client.get("/books?limit=3"))
render("02_detail", "GET", "/books/1", client.get("/books/1"))
render("03_filter", "GET", "/books?author=айтматов&available=true", client.get("/books?author=айтматов&available=true"))
render("04_create_201", "POST", "/books", client.post("/books", json={"title": "Тест", "author": "Автор", "year": 2020}))
render("05_404", "GET", "/books/9999", client.get("/books/9999"))
render("06_422", "POST", "/books  (year=5, title='')", client.post("/books", json={"title": "", "author": "A", "year": 5}))

def boom(_): raise upstream.UpstreamError()
def slow(_): raise upstream.UpstreamTimeout()
orig = upstream.fetch_cover
upstream.fetch_cover = boom
render("07_502", "GET", "/books/1/cover  (сервис обложек недоступен)", client.get("/books/1/cover"))
upstream.fetch_cover = slow
render("08_504", "GET", "/books/1/cover  (таймаут)", client.get("/books/1/cover"))
upstream.fetch_cover = orig
render("09_500", "GET", "/debug/crash", client.get("/debug/crash"))
