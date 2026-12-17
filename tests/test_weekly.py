import unittest
import sqlite3
from unittest.mock import patch
from app import init, run, DEFAULT
from weekly import weekly_matches,fetch_weekly

class WeeklyTests(unittest.TestCase):
    def setUp(self):
        self.db=sqlite3.connect(":memory:")
        self.addCleanup(self.db.close)
        init(self.db)
        self.feed=[dict(jd="招聘 Python 实习生",url="https://github.com/ruanyf/weekly/issues/12#issuecomment-1")]
    def test_intern(self):
        self.assertFalse(list(weekly_matches([dict(jd="Python 不招实习")],DEFAULT)))
        self.assertFalse(list(weekly_matches([dict(jd="Python 实习 非远程")],DEFAULT)))
    def test_local(self):
        with patch("weekly.fetch_weekly",return_value=(self.feed,"测试")):
            for i in range(2):
                result=run(self.db,dict(action="search",profile=DEFAULT,provider="weekly"))
                self.assertEqual(len(result["current"]),1)
                self.assertEqual(len(result["jobs"]),4)
                self.assertEqual(next(j for j in result["jobs"] if j.get("url"))["status"],"待确认")
    def test_cache(self):
        with patch("weekly.read_api",side_effect=[dict(items=[dict(title="谁在招人？（2025年12月）",user=dict(login="ruanyf"),number=12)]),[dict(id=1,body="实习",created_at="2025-12-02")]]) as api:
            self.assertEqual(fetch_weekly(self.db)[0],fetch_weekly(self.db)[0])
            self.assertEqual(api.call_count,2)
