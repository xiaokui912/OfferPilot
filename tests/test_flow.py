import io
import json
import sqlite3
import unittest
from unittest.mock import patch
from app import DEFAULT,init,run
from matching import rank,evidence
import sources

ITEM = dict(company_name="Demo",title="Python Intern",url="https://example.org/1",
            candidate_required_location="Worldwide",description="<p>Python and Git</p>")


class Flow(unittest.TestCase):
    def setUp(self):
        self.db = sqlite3.connect(":memory:")
        init(self.db)
        self.addCleanup(self.db.close)

    def call(self,action="load",**kwargs):
        return run(self.db,dict(action=action,**kwargs))

    def test_demo(self):
        rows = self.call()["jobs"]
        self.assertEqual([j["status"] for j in rows],["满足","待确认","冲突"])
        self.assertGreater(rows[-1]["score"],rows[0]["score"])
        self.assertEqual(self.call("clear")["jobs"],[])

    def test_negative(self):
        self.assertEqual(evidence("不会 Docker。使用 Git"),{"git":"使用 Git"})

    def test_no_words(self):
        job=dict(title="编辑",jd="写作")
        self.assertIsNone(rank(DEFAULT,[job])[0]["score"])

    def test_intern(self):
        self.assertFalse(list(sources.select_jobs([dict(ITEM,title="International Python")],DEFAULT)))
        job = next(sources.select_jobs([ITEM],DEFAULT))
        self.assertEqual(job["jd"],"Python and Git")
        self.assertEqual(job["scope"],"全球")

    def test_updates(self):
        j=dict(title="Python",company="Demo",jd="SQL",url="https://example.org/1")
        row = next(r for r in self.call("add",job=j)["jobs"] if r["company"]=="Demo")
        self.call("track",id=row["id"],stage="面试",interview="2026-12-22T09:30",note="test",feedback="误判")
        jobs=self.call("add",job=dict(j,url=j["url"]+"?utm_source=other"))["jobs"]
        self.assertEqual(len(jobs),4)
        self.assertEqual(next(r for r in jobs if r["id"]==row["id"])["stage"],"面试")

    def test_url(self):
        with self.assertRaises(ValueError):
            self.call("add",job=dict(title="x",company="y",jd="z",url="javascript:alert(1)"))

    def test_empty(self):
        with patch("app.fetch",return_value=([],"测试")):
            self.assertEqual(self.call("search",profile=DEFAULT)["current"],[])

    def test_timeout(self):
        with patch("sources.last_attempt",0),patch("sources.urlopen",side_effect=TimeoutError):
            with self.assertRaises(TimeoutError):
                self.call("search",profile=DEFAULT)
        self.assertEqual(len(self.call()["jobs"]),3)

    def test_cache(self):
        body = io.BytesIO(json.dumps(dict(jobs=[ITEM])).encode())
        with patch("sources.last_attempt",0),patch("sources.urlopen",return_value=body) as mock:
            for _ in range(2):
                out = self.call("search",profile=DEFAULT)
                self.assertEqual(out["current"],[ITEM["url"]])
            mock.assert_called_once()

    def test_model(self):
        with patch("sources.build_opener") as mock:
            mock.return_value.open.return_value=io.BytesIO(b'{"message":{"content":"ok"}}')
            self.assertEqual(self.call("ai",model="local",id=1)["answer"],"ok")

    def test_deadline(self):
        self.assertEqual(rank(DEFAULT,[dict(title="Git",jd="Git",deadline="2000-01-01")])[0]["status"],"冲突")
