from pathlib import Path
from common import run, clean, one_of

fields = ("id", "title", "priority")
schema = "CREATE TABLE IF NOT EXISTS items (id INTEGER PRIMARY KEY, title TEXT NOT NULL, priority TEXT NOT NULL)"
def create(d):
    return clean(d, "title"), one_of(d, "priority", ("low", "normal", "high"))
def present(rows):
    levels = {"high": 0, "normal": 1, "low": 2}
    items = sorted(rows, key=lambda x: levels[x["priority"]])
    return {"items": items, "summary": f"Срочных: {sum(x['priority']=='high' for x in rows)}"}

if __name__ == "__main__":
    run(schema, fields, create, present, Path(__file__).with_name("index.html"))
