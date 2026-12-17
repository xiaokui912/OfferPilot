import sqlite3
import unittest
from unittest.mock import patch
import app
from matching import evidence

class ReleaseTests(unittest.TestCase):
    def setUp(self):
        self.db = sqlite3.connect(":memory:")
        self.addCleanup(self.db.close)
        app.init(self.db)

    def search(self):
        return app.run(self.db, dict(action="search", profile=app.DEFAULT, provider="all"))

    def test_evidence_and_negative(self):
        self.assertEqual(evidence("使用 Git，不会 Docker"), {"git":"使用 Git"})

    def test_demo_progress(self):
        start = app.run(self.db, {"action":"load"})["jobs"]
        profile = dict(app.DEFAULT, resume=app.DEFAULT["resume"]+"使用 SQL 查询数据。")
        end = app.run(self.db, dict(action="save",profile=profile))["jobs"]
        self.assertEqual([start[0]["coverage"], end[0]["coverage"]], [60,80])
        self.assertGreater(end[0]["score"],start[0]["score"])
        self.assertGreater(end[-1]["score"],end[0]["score"])
        self.assertEqual(end[-1]["status"],"冲突")

    @patch("app.DEMO",True)
    def test_demo_no_network(self):
        for action in ["search","ai","deepseek"]:
            with self.assertRaisesRegex(ValueError,"演示模式"):
                app.run(self.db, dict(action=action))

    @patch("app.fetch",side_effect=TimeoutError)
    @patch("weekly.fetch_weekly",return_value=([dict(jd="AI实习",url="https://example.org/x")],"test"))
    def test_partial(self,*mocks):
        result=self.search()
        self.assertEqual(result["current"],["https://example.org/x"])
        self.assertIn("暂不可用",result["message"])

    @patch("app.fetch",side_effect=TimeoutError)
    @patch("weekly.fetch_weekly",side_effect=TimeoutError)
    def test_both_down(self,*mocks):
        with self.assertRaisesRegex(ValueError,"本地记录"):
            self.search()
        self.assertEqual(len(app.run(self.db, {"action":"load"})["jobs"]),3)

    @patch("app.fetch",return_value=([dict(title="AI Intern",company_name="Demo",url="https://example.org/x",description="AI")],"test"))
    @patch("weekly.fetch_weekly",return_value=([dict(jd="AI实习",url="https://example.org/x")],"test"))
    def test_dedupe(self,*mocks):
        self.assertEqual(len(self.search()["current"]),1)
        self.assertEqual(len(self.search()["jobs"]),4)
