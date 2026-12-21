import argparse
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
import os
from pathlib import Path

import psycopg

from common import TicketStore

PAGE = Path(__file__).with_name("index.html")
PRIORITIES = ("low", "normal", "high")


def parse_ticket(data):
    if not isinstance(data, dict):
        raise ValueError("Ожидается объект JSON")
    title = data.get("title")
    if not isinstance(title, str) or not 1 <= len(title.strip()) <= 80 or "\x00" in title:
        raise ValueError("Заявка: от 1 до 80 символов")
    try:
        title.encode("utf-8")
    except UnicodeEncodeError as exc:
        raise ValueError("Название содержит недопустимые символы") from exc
    priority = data.get("priority")
    if priority not in PRIORITIES:
        raise ValueError("Недопустимый приоритет")
    return title.strip(), priority


def make_handler(store):
    class Handler(BaseHTTPRequestHandler):
        timeout = 5

        def send(self, value, code=200, html=False):
            body = value.encode("utf-8") if html else json.dumps(value, ensure_ascii=False).encode("utf-8")
            self.send_response(code)
            self.send_header("Content-Type", ("text/html" if html else "application/json") + "; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.send_header("X-Content-Type-Options", "nosniff")
            self.end_headers()
            self.wfile.write(body)

        def do_GET(self):
            try:
                if self.path == "/":
                    self.send(PAGE.read_text(encoding="utf-8"), html=True)
                elif self.path == "/healthz":
                    store.ready()
                    self.send({"status": "ok"})
                elif self.path == "/api/items":
                    items = store.list_items()
                    high = sum(item["priority"] == "high" for item in items)
                    self.send({"items": items, "summary": f"Срочных: {high}"})
                else:
                    self.send({"error": "Не найдено"}, 404)
            except psycopg.Error:
                self.send({"error": "База данных недоступна"}, 503)

        def do_POST(self):
            if self.path != "/api/items":
                self.send({"error": "Не найдено"}, 404)
                return
            try:
                size = int(self.headers.get("Content-Length", "0"))
                if not 0 < size <= 4096:
                    raise ValueError("Недопустимый размер запроса")
                data = json.loads(self.rfile.read(size))
                title, priority = parse_ticket(data)
            except ValueError as exc:
                self.send({"error": str(exc)}, 400)
                return
            try:
                item_id = store.add(title, priority)
            except psycopg.Error:
                self.send({"error": "База данных недоступна"}, 503)
                return
            self.send({"id": item_id}, 201)

    return Handler


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=8000)
    args = parser.parse_args()
    if not os.environ.get("POSTGRES_PASSWORD"):
        parser.exit(1, "Задайте POSTGRES_PASSWORD перед запуском.\n")
    store = TicketStore()
    try:
        store.initialize()
    except psycopg.Error:
        parser.exit(1, "Не удалось подключиться к PostgreSQL или подготовить таблицу.\n")
    with ThreadingHTTPServer((args.host, args.port), make_handler(store)) as server:
        server.serve_forever()


if __name__ == "__main__":
    main()
