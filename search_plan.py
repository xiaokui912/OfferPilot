"""只生成搜索计划，不联网。"""
from skills import extract_skills, SKILLS

RULES = [
    ("CAE 仿真软件开发", ("C++", "仿真")),
    ("工业软件开发", ("C++", "MFC")),
    ("Python 自动化", ("Python", "自动化")),
    ("Linux C++ 开发", ("Linux", "C++")),
]


def search_plan(resume, targets, explore=True, *, work_cities=()):
    """保留不限城市的远程搜索。接受到岗时可额外传入城市。"""
    plan = []
    seen = set()

    def add(role, source, evidence):
        role = " ".join(role.split())
        key = role.casefold()
        if role and key not in seen:
            seen.add(key)
            for region in dict.fromkeys(["远程", *(c.strip() for c in work_cities if c.strip())]):
                plan.append({"query": f"{role} {region} 实习", "source": source,
                             "evidence": evidence})

    for role in targets:
        add(role, "指定", [])

    if explore:
        words = set(extract_skills(resume, SKILLS + ("MFC",)))
        for role, terms in RULES:
            if all((t in resume if t in ("仿真", "自动化") else t.lower() in words)
                   for t in terms):
                add(role, "探索", list(terms))
    return plan


if __name__ == "__main__":
    for item in search_plan("使用C++开发仿真原型，参与MFC界面开发", ["AI Builder"]):
        print(item["source"], item["query"], "、".join(item["evidence"]))
