"""可解释排序。条件决定分组，词语相似度只决定组内顺序。"""
import math
import re
from collections import Counter
from datetime import date
from location import JobLocation, check_location
from skills import SKILLS, extract_skills

WORDS = SKILLS + tuple("AI LLM RAG Agent PyTorch TensorFlow SQL MySQL Docker Java JavaScript TypeScript Go Rust MATLAB MFC CMake Qt BSP CUDA FastAPI Flask Redis Excel SolidWorks CAD NLP LangChain Pandas NumPy OpenCV 深度学习 机器学习 数据分析 嵌入式 仿真 自动化".split())
LABELS = ["满足", "待确认", "冲突"]


def split(text):
    return tuple(x.strip() for x in re.split(r"[,，、\n]", text) if x.strip())


def evidence(resume):
    # 保留原句，否定或计划学习的句子不作为正面依据。
    found = {}
    for line in re.split(r"[。；;，,！!\n]", resume):
        if re.search(r"不会|尚未|不懂|没有|不熟|未掌握|未学|计划学|准备学|无经验|不了解|\b(no|not|never)\b", line, re.I):
            continue
        for word in extract_skills(line, WORDS):
            found.setdefault(word, line.strip())
    return found


def vector(text):
    tokens = re.findall(r"[a-z0-9_]+[+#]*|[一-鿿]+", text.lower())
    counts = Counter()
    for token in tokens:
        if token[0] >= "一":
            counts.update(token[i:i+2] for i in range(max(1, len(token)-1)))
        else:
            counts[token] += 1
    return counts


def similarities(documents):
    vectors = [vector(doc) for doc in documents]
    frequency = Counter(word for v in vectors for word in v)
    for v in vectors:
        for word in v:
            v[word] *= 1 + math.log((1+len(vectors))/(1+frequency[word]))
        norm = math.sqrt(sum(x*x for x in v.values())) or 1
        for word in v:
            v[word] /= norm
    return [sum(value*vectors[0][word] for word,value in v.items()) for v in vectors[1:]]


def conditions(p, j):
    loc = JobLocation(j.get("mode",""), j.get("company_city",""), split(j.get("city","")),
                      j.get("scope",""), j.get("country",""), split(j.get("remote_cities","")))
    checks = [check_location(loc, country=p["country"], city=p["city"],
                             remote_only=p["remote"], wanted=split(p["wanted"]))]
    for key, unit in [("hours","小时/周"), ("days","天/周"), ("months","个月")]:
        if not p.get(key):
            continue
        value = j.get(key)
        if not value:
            checks.append(("待确认", "未明确最低投入（"+unit+"）"))
        else:
            checks.append(("满足" if int(value)<=int(p[key]) else "冲突",
                           f"要求 {value} {unit}，可投入 {p[key]}"))
    if p["intern"]:
        kind = j.get("kind","")
        checks.append(("满足" if kind=="实习" else "冲突" if kind=="非实习" else "待确认",
                       kind or "需核实是否招实习生"))
    if j.get("deadline"):
        checks.append(("冲突" if j["deadline"] < date.today().isoformat() else "满足",
                       "截止 "+j["deadline"]))
    return checks


def rank(profile, jobs):
    proof = evidence(profile["resume"])
    similarity = similarities([profile["resume"]]+[j["title"]+" "+j["jd"] for j in jobs])
    results = []
    for job, sim in zip(jobs, similarity):
        words = extract_skills(job["title"]+" "+job["jd"], WORDS)
        hits = {word:proof[word] for word in words if word in proof}
        missing = [w for w in words if w not in hits]
        coverage = len(hits)/len(words) if words else None
        score = round(100*(.75*coverage+.25*sim)) if words else None
        checks = conditions(profile, job)
        status = max((s for s,_ in checks), key=LABELS.index)
        advice = []
        if hits:
            advice.append("把涉及 "+ "、".join(list(hits)[:3])+" 的项目提前，说明本人做了什么、怎样验证结果。")
        if missing:
            advice.append("核对 "+ "、".join(missing[:4])+" 是必需还是加分项。有实践才补写，学习中请标明进度。")
        if not words:
            advice.append("词表未识别到岗位技能，请阅读原文，暂不评分。")
        results.append(dict(job, coverage=round(100*coverage,1) if coverage is not None else None, hits=hits, missing=missing, score=score, similarity=round(sim*100,1),
                            checks=checks, status=status, advice=advice))
    return sorted(results,key=lambda j:(LABELS.index(j["status"]), -(j["score"] if j["score"] is not None else -1)))
