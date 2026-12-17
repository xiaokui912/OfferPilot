import unittest
from location import JobLocation, check_location
from search_plan import search_plan


class LocationTests(unittest.TestCase):
    def test_remote(self):
        cases = [
            (JobLocation("远程", "上海", remote_scope="全国", country="中国"), "满足"),
            (JobLocation("远程", "成都", remote_scope="全国", country="日本"), "冲突"),
            (JobLocation("远程", remote_scope="全国"), "待确认"),
            (JobLocation("远程", remote_scope="全球"), "满足"),
            (JobLocation("远程", remote_scope="限城市", remote_cities=("北京",)), "冲突"),
            (JobLocation("远程", "成都"), "待确认"),
            (JobLocation("混合", "成都"), "冲突"),
            (JobLocation(), "待确认"),
        ]
        for job, expected in cases:
            with self.subTest(job=job):
                self.assertEqual(check_location(job, country="中国", city="成都")[0], expected)

    def test_no_user_city(self):
        job = JobLocation("远程", remote_scope="限城市", remote_cities=("北京",))
        self.assertEqual(check_location(job)[0], "待确认")

    def test_workplace(self):
        for cities, result in [((), "待确认"), (("上海",), "冲突"), (("成都", "上海"), "满足")]:
            job = JobLocation("现场", "成都", cities)
            self.assertEqual(check_location(job, remote_only=False, wanted=("成都",))[0], result)

    def test_queries(self):
        rows = search_plan("C++仿真", ["AI"], work_cities=["成都", "成都"])
        self.assertEqual([x["query"] for x in rows], [
            "AI 远程 实习", "AI 成都 实习", "CAE 仿真软件开发 远程 实习", "CAE 仿真软件开发 成都 实习"])
