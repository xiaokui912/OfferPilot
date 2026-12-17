import sqlite3
import unittest
from app import DEFAULT, init, run
from sources import plan, select_jobs


class Directions(unittest.TestCase):
    def setUp(self):
        self.db = sqlite3.connect(":memory:")
        self.addCleanup(self.db.close)
        init(self.db)
        self.p = dict(DEFAULT, targets="AI", resume="C++仿真", excluded=["CAE 仿真软件开发"])

    def test_preview(self):
        rows = run(self.db, dict(action="preview", profile=self.p))["plan"]
        self.assertEqual(rows[1]["evidence"], ["C++", "仿真"])
        self.assertEqual(run(self.db, dict(action="load"))["profile"], DEFAULT)

    def test_saved_selection(self):
        run(self.db, dict(action="save", profile=self.p))
        p = run(self.db, dict(action="load"))["profile"]
        self.assertEqual(p["excluded"], self.p["excluded"])
        feed = [dict(title="CAE Intern", company_name="Example", description="CAE",
                     url="https://example.org/jobs/1")]
        self.assertFalse(list(select_jobs(feed, p)))
        p["excluded"] = []
        self.assertEqual(len(list(select_jobs(feed, p))), 1)

    def test_explicit_wins(self):
        rows = plan(dict(self.p, targets="CAE 仿真软件开发"))
        self.assertEqual([item["source"] for item in rows], ["指定"])
