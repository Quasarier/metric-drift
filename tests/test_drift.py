import sqlite3
import tempfile
import unittest
from pathlib import Path

from examples.build import build
from scripts.drift import compare


class DriftTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.db = Path(temp.name) / "sample #1.db"
        build(self.db)

    def pair(self, left, right):
        def query(name):
            return Path("examples", name + ".sql")
        result = compare(self.db, query(left), query(right), query(left + "_rows"), query(right + "_rows"))
        changes = result["breakdown"]["changes"]
        self.assertEqual(sum(int(row["delta"]) for row in changes), int(result["delta"]))
        return result

    def custom(self, sql):
        path = self.db.with_suffix(".sql")
        path.write_text(sql, encoding="utf8")
        return path

    def test_filter(self):
        result = self.pair("paid", "all_statuses")
        self.assertEqual(result["delta"], "450")
        self.assertEqual(result["breakdown"]["changes"][0]["id"], "002")

    def test_date_boundary(self):
        result = self.pair("paid", "inclusive")
        self.assertEqual(result["breakdown"]["changes"][0]["id"], "004")

    def test_fanout(self):
        row = self.pair("paid", "tagged")["breakdown"]["changes"][0]
        self.assertEqual((row["id"], row["left_rows"], row["right_rows"], row["delta"]), ("001",1,2,"1200"))

    def test_count_grain(self):
        self.assertEqual(self.pair("count_orders", "count_tags")["delta"], "1")

    def test_discount(self):
        self.assertEqual(self.pair("paid", "net")["delta"], "-200")

    def test_null(self):
        change = self.pair("net", "known_discount")["breakdown"]["changes"][0]
        self.assertEqual((change["id"], change["reason"], change["delta"]), ("003","left_only","-500"))

    def test_equal_totals_different_keys(self):
        result = self.pair("all_statuses", "inclusive")
        self.assertTrue(result["totals_equal"])
        self.assertEqual([c["delta"] for c in result["breakdown"]["changes"]], ["-450","450"])

    def test_identical(self):
        self.assertEqual(self.pair("paid", "paid")["breakdown"]["changes"], [])

    def test_multiple_causes(self):
        result = self.pair("paid", "mixed")
        self.assertEqual((result["left"], result["right"], result["delta"]), ("1800","3050","1250"))
        self.assertEqual([c["delta"] for c in result["breakdown"]["changes"]], ["800","450"])

    def test_controlled_steps(self):
        names = ["paid", "all_statuses", "all_tagged", "mixed"]
        deltas = [compare(self.db, f"examples/{a}.sql", f"examples/{b}.sql")["delta"]
                  for a,b in zip(names, names[1:])]
        self.assertEqual(deltas, ["450","1200","-400"])

    def test_bad_breakdown(self):
        with self.assertRaisesRegex(ValueError, "disagree"):
            compare(self.db, "examples/paid.sql", "examples/net.sql",
                    "examples/paid_rows.sql", "examples/paid_rows.sql")

    def test_invalid_scalars(self):
        for sql in ["SELECT NULL", "SELECT 1,2", "SELECT 1 WHERE 0", "SELECT id FROM orders", "SELECT '3'"]:
            with self.subTest(sql=sql), self.assertRaises(ValueError):
                compare(self.db, self.custom(sql), "examples/net.sql")

    def test_read_only(self):
        for sql in ["DELETE FROM orders", "ATTACH ':memory:' AS other", "PRAGMA user_version=1",
                    "SELECT load_extension('x')", "SELECT 1; SELECT 2"]:
            with self.subTest(sql=sql), self.assertRaises(sqlite3.Error):
                compare(self.db, self.custom(sql), "examples/net.sql")
        self.assertEqual(self.pair("paid", "paid")["left"], "1800")
