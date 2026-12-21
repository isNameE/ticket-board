import json
import os
import unittest
from urllib.error import HTTPError
from urllib.request import Request, urlopen
from uuid import uuid4

BASE_URL = os.environ.get("TEST_BASE_URL")


class ParsingTests(unittest.TestCase):
    def test_create_preserves_unicode_and_trims_spaces(self):
        from app import parse_ticket

        self.assertEqual(parse_ticket({"title": "  Сбой  ", "priority": "high"}), ("Сбой", "high"))

    def test_invalid_payloads(self):
        from app import parse_ticket

        for data in [{}, [], {"title": "x", "priority": "urgent"},
                     {"title": "x" * 81, "priority": "low"}, {"title": "a\x00b", "priority": "normal"}]:
            with self.subTest(data=data), self.assertRaises(ValueError):
                parse_ticket(data)


@unittest.skipUnless(BASE_URL, "Укажите TEST_BASE_URL для HTTP-проверки")
class LiveTests(unittest.TestCase):
    def call(self, path, data=None):
        body = None if data is None else json.dumps(data).encode("utf-8")
        req = Request(BASE_URL + path, data=body, headers={"Content-Type": "application/json"})
        with urlopen(req, timeout=10) as response:
            return response.status, response.read()

    def test_health_page_and_ticket_order(self):
        status, body = self.call("/healthz")
        self.assertEqual((status, json.loads(body)), (200, {"status": "ok"}))
        self.assertIn(b"<form>", self.call("/")[1])
        suffix = uuid4().hex
        titles = ["Сбой уведомлений ' " + suffix, "Плановое обновление " + suffix]
        ids = []
        for title, priority in zip(titles, ("high", "low")):
            status, body = self.call("/api/items", {"title": title, "priority": priority})
            self.assertEqual(status, 201)
            ids.append(json.loads(body)["id"])
        self.assertGreater(ids[1], ids[0])
        _, body = self.call("/api/items")
        data = json.loads(body)
        selected = [item["title"] for item in data["items"] if item["id"] in ids]
        self.assertEqual(selected, titles)
        self.assertEqual(data["summary"], f"Срочных: {sum(i['priority'] == 'high' for i in data['items'])}")

    def test_invalid_and_unknown_requests(self):
        with self.assertRaises(HTTPError) as exc:
            self.call("/api/items", {})
        self.assertEqual(exc.exception.code, 400)
        with self.assertRaises(HTTPError) as exc:
            self.call("/absent")
        self.assertEqual(exc.exception.code, 404)


if __name__ == "__main__":
    unittest.main()
