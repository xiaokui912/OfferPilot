import unittest
from skills import extract_skills


class SkillTests(unittest.TestCase):
    def test_chinese(self):
        self.assertEqual(extract_skills("熟悉C++开发"), ["c++"])

    def test_c_family(self):
        self.assertEqual(extract_skills("C语言、C++和C#"), ["c", "c++", "c#"])

    def test_github(self):
        self.assertEqual(extract_skills("GitHub GitLab", ["Git"]), [])

    def test_symbols(self):
        self.assertEqual(extract_skills("NodeXjs Node.js"), ["node.js"])

    def test_order(self):
        self.assertEqual(extract_skills("git与Python、GIT"), ["git", "python"])

    def test_invalid(self):
        self.assertEqual(extract_skills("C+++ abc Computer _Git Git2 C#x"), [])

    def test_custom(self):
        self.assertEqual(extract_skills("使用Docker部署", ["Docker"]), ["docker"])

    def test_c_only(self):
        self.assertEqual(extract_skills("C++和C#", ["C"]), [])

    def test_empty(self):
        self.assertEqual(extract_skills(""), [])
        with self.assertRaises(ValueError):
            extract_skills("Git", [])
