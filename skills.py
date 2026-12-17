"""从文本中提取技能词表内的名称。匹配结果不代表熟练程度。"""
import re

SKILLS = ("C", "C++", "C#", "Git", "GitHub", "Python", "Node.js", "Linux")


def build_pattern(skills):
    names = sorted({s.strip().lower() for s in skills if s.strip()},
                   key=lambda s: (-len(s), s))
    if not names:
        raise ValueError("技能词表不能为空")
    alternatives = "|".join(re.escape(name) for name in names)
    return re.compile(rf"(?<![a-z0-9_])(?:{alternatives})(?![a-z0-9_+#])")


def extract_skills(text, skills=SKILLS):
    pattern = build_pattern(skills)
    matches = pattern.findall(text.lower())
    return list(dict.fromkeys(matches))  # 保留首次出现顺序，去掉重复项


if __name__ == "__main__":
    resume = "熟悉C++开发，使用GitHub，学过Python。"
    job = "要求C++、Git，熟悉Node.js加分。"
    left = extract_skills(resume)
    right = extract_skills(job)
    print("简历提及", left)
    print("岗位提及", right)
    print("共同提及", sorted(set(left) & set(right)))
    print("简历未提及", sorted(set(right) - set(left)))
