"""第一课：观察两种分词规则。仅使用 Python 标准库，不上传数据。"""
import re
import sys

DEFAULT = r"(?u)\b\w\w+\b"
CUSTOM = r"(?<![a-z0-9_])c\+\+(?!\+)|(?u:\b\w\w+\b)"


def tokens(text, pattern=DEFAULT):
    return re.findall(pattern, text.lower())


def compare(resume, job, pattern):
    left = tokens(resume, pattern)
    right = tokens(job, pattern)
    print("简历词表", left)
    print("岗位词表", right)
    print("共同词", sorted(set(left) & set(right)))


def check():
    assert tokens("C++ Git") == ["git"]
    assert tokens("C++ Git", CUSTOM) == ["c++", "git"]
    assert tokens("C++开发", CUSTOM) == ["c++", "开发"]
    assert tokens("C", CUSTOM) == []
    assert tokens("C+++", CUSTOM) == []
    assert tokens("熟悉C++开发", CUSTOM) == ["熟悉c", "开发"]  # 已知局限，留待下一课
    print("6 个测试通过，含 1 个已知局限的复现。")


if __name__ == "__main__":
    resume = "C++ Git"
    job = "C++ Python"
    if "--test" in sys.argv:
        check()
    else:
        print("默认规则")
        compare(resume, job, DEFAULT)
        if "--fix" in sys.argv:
            print("加入 C++ 特例")
            compare(resume, job, CUSTOM)

