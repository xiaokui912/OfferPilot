"""中文招聘月帖。只访问固定公开端点，在本机按方向筛选。"""
import json
import re
import time
from datetime import date
from urllib.parse import urlencode
from urllib.request import Request, urlopen
from sources import plan

ROOT = "https://api.github.com"
REPO = "/repos/ruanyf/weekly/issues/"
SOURCE = "周刊 · 谁在招人"


def read_api(path):
    req = Request(ROOT + path, headers={"User-Agent":"OfferPilot/1.3"})
    with urlopen(req, timeout=22) as r:
        return json.load(r)


def fetch_weekly(db):
    row = db.execute("select value from config where key='weekly_v1'").fetchone()
    if row:
        stamp, title, feed = json.loads(row[0])
        if time.time()-stamp < 3600:
            return feed, title+" · 缓存"
    query = urlencode(dict(q="repo:ruanyf/weekly in:title 谁在招人",sort="created",order="desc",per_page=20))
    items = read_api("/search/issues?"+query)["items"]
    today = date.today().strftime("%Y%m")
    for item in items:
        match = re.search(r"谁在招人.*?(20\d\d)年(\d{1,2})月", item["title"])
        if (match and item["user"]["login"].lower()=="ruanyf"
                and match[1]+match[2].zfill(2) <= today):
            break
    else:
        raise ValueError("未找到官方招聘月帖，请稍后再试")
    num = int(item["number"])
    feed = []
    for page in range(1,4):
        rows = read_api(f"{REPO}{num}/comments?per_page=100&page={page}")
        for r in rows:
            body = (r.get("body") or "").strip()
            if body:
                feed.append(dict(jd=body[:16000],published=r["created_at"][:10],
                    url=f"https://github.com/ruanyf/weekly/issues/{num}#issuecomment-{int(r['id'])}"))
        if len(rows)<100:
            break
    title = item["title"]+" · #"+str(num)
    db.execute("insert or replace into config values('weekly_v1',?)",
               (json.dumps([time.time(),title,feed],ensure_ascii=False),))
    db.commit()
    return feed,title


def weekly_matches(feed, profile):
    terms = []
    for entry in plan(profile):
        role = entry["query"].rsplit(" ",2)[0]
        words = re.sub(r"开发|自动化|仿真软件","",role).strip() or role
        terms.append((entry["source"],role,words.split()))
    for post in feed:
        body = post["jd"]
        text = re.sub(r"https?://\S+", " ", body)
        if re.search(r"招聘已结束|已停止招聘|已招满",text[:100]):
            continue
        intern = re.search(r"实习|\bintern(?:ship)?s?\b",text,re.I)
        if profile["intern"] and (not intern or re.search(r"(?:不招|不接受|暂无|无|不提供)实习",text)):
            continue
        if profile["remote"] and re.search(r"(?:不支持|不可|不接受|非|无法|不能)远程",text):
            continue
        for channel,role,words in terms:
            if all(re.search(r"(?<![a-z0-9])"+re.escape(w)+r"(?![a-z0-9+#])",text,re.I) for w in words):
                first = next((s.strip(" #*->") for s in text.splitlines() if len(s.strip(" #*->"))>=3),"招聘线索")
                yield dict(post,company="公司见原帖",title=first[:70],source=SOURCE,
                           channel=channel,role=role,mode="",kind="",region="地点见原帖")
                break
