# Ticket Board

A local ticket board with a Python HTTP backend and SQLite persistence. Create tickets, assign priorities, and see a summary of the queue.

## Run

Python 3.10+ is sufficient; no third-party packages are required.

```sh
python3 app.py --port 8000 --db ticket-board.sqlite
```

Open http://127.0.0.1:8000. The service binds to the loopback interface. `GET /api/items` returns the tickets and summary. To add a ticket, send `POST /api/items` with JSON such as `{"title":"Notification delay","priority":"high"}`.

## Verify

```sh
python3 test_app.py
```

Records persist across restarts. The application is designed for local use, with no sign-in or public deployment. Use synthetic ticket data. AI assistance was used in preparing this repository.
