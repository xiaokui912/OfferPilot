import unittest
from search_plan import search_plan


class PlanTests(unittest.TestCase):
    def test_explicit_first(self):
        rows = search_plan("C++仿真 MFC", ["AI Builder", "工业软件开发"])
        self.assertEqual([r["source"] for r in rows], ["指定", "指定", "探索"])
        self.assertEqual(rows[-1]["evidence"], ["C++", "仿真"])

    def test_no_expansion(self):
        self.assertEqual(search_plan("C++仿真", [], explore=False), [])

    def test_no_false_c(self):
        self.assertEqual(search_plan("C语言仿真", []), [])

    def test_only_explore(self):
        self.assertEqual(search_plan("C++仿真", [])[0]["query"], "CAE 仿真软件开发 远程 实习")

    def test_deduplicate(self):
        self.assertEqual(len(search_plan("", [" AI Builder", "ai  builder", " "])), 1)
