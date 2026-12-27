"""Reconcile two scalar SQL metrics against one read-only SQLite snapshot."""
import argparse
import json
import math
import sqlite3
import time
from collections import defaultdict
from contextlib import closing
from decimal import Decimal, localcontext
from pathlib import Path


def authorize(action, first, second, database, source):
    if action in (sqlite3.SQLITE_SELECT, sqlite3.SQLITE_READ, sqlite3.SQLITE_RECURSIVE):
        return sqlite3.SQLITE_OK
    if action == sqlite3.SQLITE_FUNCTION and second.lower() not in {
        "load_extension", "writefile", "readfile", "fts3_tokenizer"
    }:
        return sqlite3.SQLITE_OK
    return sqlite3.SQLITE_DENY


def amount(value):
    if not isinstance(value, (int, float)) or not math.isfinite(value):
        raise ValueError("Expected a finite numeric value. Handle NULL explicitly in SQL.")
    return Decimal(str(value))


def rows(db, path, width):
    cursor = db.execute(Path(path).read_text(encoding="utf-8-sig"))
    if not cursor.description or len(cursor.description) != width:
        raise ValueError(f"{path} must return {width} column(s)")
    return cursor


def scalar(db, path):
    result = rows(db, path, 1).fetchmany(2)
    if len(result) != 1:
        raise ValueError(f"{path} must return exactly one row")
    return amount(result[0][0])


def contributions(db, path):
    groups = defaultdict(list)
    for key, value in rows(db, path, 2):
        if not isinstance(key, str) or not key.strip():
            raise ValueError(f"{path} needs nonblank text IDs. Use CAST(id AS TEXT).")
        groups[key].append(amount(value))
    return groups


def reconcile(left, right, totals):
    changes = []
    observed = [Decimal(0), Decimal(0)]
    increases = decreases = Decimal(0)
    for key in sorted(left.keys() | right.keys()):
        a, b = left.get(key, []), right.get(key, [])
        before, after = sum(a, Decimal(0)), sum(b, Decimal(0))
        observed[0] += before
        observed[1] += after
        if sorted(a) == sorted(b):
            continue
        if not a:
            reason = "right_only"
        elif not b:
            reason = "left_only"
        elif len(a) != len(b):
            reason = "row_count_changed"
        else:
            reason = "values_changed"
        diff = after - before
        increases += max(diff, 0)
        decreases += min(diff, 0)
        changes.append(dict(id=key, reason=reason, left_rows=len(a), right_rows=len(b),
                            left=str(before), right=str(after), delta=str(diff)))
    if observed != totals:
        raise ValueError(f"Contribution sums {list(map(str, observed))} disagree with metrics "
                         f"{list(map(str, totals))}. Check grain, rounding and filters.")
    changes.sort(key=lambda item: -abs(Decimal(item["delta"])))
    return dict(increases=str(increases), decreases=str(decreases), changes=changes,
                keys_compared=len(left.keys() | right.keys()))


def compare(database, left, right, left_rows=None, right_rows=None):
    if bool(left_rows) != bool(right_rows):
        raise ValueError("Provide both contribution queries together")
    uri = Path(database).resolve().as_uri() + "?mode=ro"
    with closing(sqlite3.connect(uri, uri=True)) as db, localcontext() as context:
        context.prec = 800  # Covers sums across SQLite's finite binary64 range.
        db.execute("PRAGMA query_only=ON")
        db.execute("PRAGMA trusted_schema=OFF")
        db.execute("BEGIN")
        db.set_authorizer(authorize)
        deadline = time.monotonic() + 30
        db.set_progress_handler(lambda: time.monotonic() > deadline, 10000)
        totals = [scalar(db, left), scalar(db, right)]
        delta = totals[1] - totals[0]
        report = dict(left=str(totals[0]), right=str(totals[1]), delta=str(delta),
                      totals_equal=delta == 0)
        if left_rows:
            report["breakdown"] = reconcile(contributions(db, left_rows),
                                            contributions(db, right_rows), totals)
        return report


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("database")
    parser.add_argument("left")
    parser.add_argument("right")
    parser.add_argument("--left-rows")
    parser.add_argument("--right-rows")
    args = parser.parse_args()
    try:
        print(json.dumps(compare(**vars(args)), indent=2))
    except (OSError, sqlite3.Error, ValueError) as error:
        parser.error(str(error))
