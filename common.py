import os

import psycopg
from psycopg.rows import dict_row

CREATE_ITEMS = """
CREATE TABLE IF NOT EXISTS items (
    id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    title text NOT NULL CHECK (char_length(title) BETWEEN 1 AND 80),
    priority text NOT NULL CHECK (priority IN ('low', 'normal', 'high'))
)
"""
LIST_ITEMS = """
SELECT id, title, priority
FROM items
ORDER BY CASE priority WHEN 'high' THEN 0 WHEN 'normal' THEN 1 ELSE 2 END, id DESC
"""


class TicketStore:
    """A connection belongs to one operation, not to the whole HTTP server."""

    def connect(self):
        return psycopg.connect(
            host=os.environ.get("POSTGRES_HOST", "127.0.0.1"),
            port=os.environ.get("POSTGRES_PORT", "5432"),
            dbname=os.environ.get("POSTGRES_DB", "ticketboard"),
            user=os.environ.get("POSTGRES_USER", "ticketboard"),
            password=os.environ["POSTGRES_PASSWORD"],
            connect_timeout=3,
            options="-c statement_timeout=5000",
            row_factory=dict_row,
        )

    def initialize(self):
        with self.connect() as connection:
            connection.execute(CREATE_ITEMS)

    def ready(self):
        with self.connect() as connection:
            connection.execute("SELECT 1 FROM items LIMIT 1")

    def list_items(self):
        with self.connect() as connection:
            return connection.execute(LIST_ITEMS).fetchall()

    def add(self, title, priority):
        with self.connect() as connection:
            row = connection.execute(
                "INSERT INTO items (title, priority) VALUES (%s, %s) RETURNING id",
                (title, priority),
            ).fetchone()
            return row["id"]
