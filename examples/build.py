import csv
import sqlite3
import sys
from contextlib import closing
from pathlib import Path


def build(path):
    with closing(sqlite3.connect(path)) as db, db:
        db.execute("CREATE TABLE orders(id TEXT PRIMARY KEY, day TEXT, status TEXT, cents INTEGER, discount INTEGER)")
        db.execute("CREATE TABLE tags(order_id TEXT, tag TEXT)")
        for table in ("orders", "tags"):
            with Path(__file__).with_name(table + ".csv").open(newline="") as stream:
                data = csv.reader(stream)
                headers = next(data)
                params = ",".join("?" for _ in headers)
                db.executemany(f"INSERT INTO {table} VALUES ({params})",
                               ([value or None for value in row] for row in data))


if __name__ == "__main__":
    build(sys.argv[1])
