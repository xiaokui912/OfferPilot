"""OfferPilot 本机服务。运行 python app.py，按 Ctrl+C 停止。"""
import json
import sqlite3
import sys
import tempfile
import webbrowser
from contextlib import closing
from pathlib import Path
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlsplit, parse_qsl, urlencode
from matching import rank
from sources import analyze, fetch, plan, select_jobs, validate

DEMO = False
ROOT = Path(__file__).resolve().parent
DATABASE = ROOT / "private" / "jobs.sqlite3"
DEFAULT = dict(resume="用 C++ 编写仿真程序，使用 Git 管理版本。正在学习 Linux 和 Python。参与 MFC 界面开发。",
               targets="AI, Python, C++", remote=True, intern=True, explore=True,
               country="", city="", wanted="", hours="30", days="", months="")
DEMOS = [
    dict(company="星屿计算",title="Python 自动化实习生",jd="使用 Python 和 Git 编写测试，维护 Linux 上的自动化脚本。SQL 加分。",
         mode="远程",scope="全球",hours="24",salary="180 元/天",region="全球"),
    dict(company="云杉智能",title="AI 应用开发实习生",jd="参与 RAG 检索评估，使用 Python、FastAPI 和 Git 搭建服务。",
         mode="远程",hours="25",region="远程范围未说明",salary="面议"),
    dict(company="折线科技",title="C++ 仿真实习生",jd="基于 C++ 和 MFC 开发仿真工具，使用 Git。每周到岗 4 天。",
         mode="混合",city="成都",days="4",hours="32",salary="220 元/天",region="成都"),
]


def init(db):
    db.executescript("""
    create table if not exists config(key text primary key,value text);
    create table if not exists jobs(id integer primary key,link text unique,identity text,
      body text,stage text default '待考虑',interview text default '',note text default '',feedback text default '');
    """)
    if not db.execute("select 1 from config where key='profile'").fetchone():
        save_profile(db, DEFAULT)
        for demo in DEMOS:
            put(db,dict(demo,source="虚构演示",kind="实习",channel="样例"))
    db.commit()


def save_profile(db,p):
    db.execute("insert or replace into config values('profile',?)",(json.dumps(p),))


def put(db,j):
    validate(j)
    link = None
    if j.get("url"):
        u = urlsplit(j["url"])
        query = urlencode([(k,v) for k,v in parse_qsl(u.query) if not k.startswith("utm_")])
        link = u._replace(netloc=u.netloc.lower(),query=query).geturl()
    identity = json.dumps([" ".join(j.get(k,"").lower().split()) for k in
                           ("source","company","title","region","city","mode")])
    row = db.execute("select id from jobs where link=? or (identity=? and (link is null or ? is null))",
                     (link,identity,link)).fetchone()
    if row:
        db.execute("update jobs set body=?,identity=?,link=? where id=?",(json.dumps(j),identity,link,row[0]))
    else:
        db.execute("insert into jobs(link,identity,body) values(?,?,?)",(link,identity,json.dumps(j)))


def run(db,data):
    action = data.get("action")
    if DEMO and action in ("deepseek", "ai", "search"):
        raise ValueError("演示模式不联网。请用普通模式体验在线功能。")
    if action == "deepseek":
        from deepseek_client import ask
        return dict(answer=ask(data.get("task"), data.get("text"), data.get("key")))
    p = json.loads(db.execute("select value from config where key='profile'").fetchone()[0])
    if action == "preview":
        return dict(plan=plan(data["profile"], include_disabled=True))
    message = ""
    if action in ("save","search"):
        p = {key:data["profile"][key] for key in DEFAULT}
        excluded = data["profile"].get("excluded", [])
        if not isinstance(excluded, list) or not all(isinstance(item, str) for item in excluded):
            raise ValueError("请检查推荐方向")
        p["excluded"] = excluded
        save_profile(db,p)
        db.commit()
    if action=="search":
        if not plan(p):
            raise ValueError("请填写目标方向，或至少勾选一个推荐方向")
        from weekly import fetch_weekly, weekly_matches
        providers = {"weekly": ("中文月帖", fetch_weekly, weekly_matches),
                     "remotive": ("Remotive", fetch, select_jobs)}
        requested = data.get("provider", "remotive")
        keys = list(providers) if requested == "all" else [requested]
        matches, reports, seen = [], [], set()
        successes = 0
        for key in keys:
            name, load, select = providers[key]
            try:
                feed, origin = load(db)
                rows = list(select(feed, p))
            except (OSError, ValueError, KeyError, TypeError) as exc:
                if len(keys) == 1:
                    raise
                reports.append(f"{name} 暂不可用（{type(exc).__name__}）")
                continue
            successes += 1
            reports.append(f"{name} · {origin} · {len(feed)} 条中匹配 {len(rows)} 条")
            for job in rows:
                if job["url"] not in seen:
                    matches.append(job)
                    seen.add(job["url"])
        if not successes:
            raise ValueError("；".join(reports)+"。可继续查看本地记录。")
        message = "；".join(reports)
        if not matches:
            message += "。没有命中，请调整方向或检查仅搜实习选项。"
        for job in matches:
            put(db,job)
    elif action=="add":
        put(db,dict(data["job"],channel="手动",source="手动录入"))
        message = "已保存岗位并重新评分"
    elif action=="clear":
        for i,body in db.execute("select id,body from jobs").fetchall():
            if json.loads(body)["source"]=="虚构演示":
                db.execute("delete from jobs where id=?",(i,))
    elif action=="track":
        db.execute("update jobs set stage=?,interview=?,note=?,feedback=? where id=?",
                   tuple(data[k] for k in ("stage","interview","note","feedback","id")))
        message = "进度已保存"
    db.commit()
    jobs = [dict(json.loads(body),id=i,stage=s,interview=t,note=n,feedback=f)
            for i,body,s,t,n,f in db.execute("select id,body,stage,interview,note,feedback from jobs order by id desc")]
    ranked = rank(p,jobs)
    if action=="ai":
        job = next(j for j in ranked if j["id"]==data["id"])
        return dict(answer=analyze(data["model"],job))
    return dict(demo=DEMO,profile=p,jobs=ranked,plan=plan(p),message=message,
                current=[j["url"] for j in matches] if action=="search" else None)


class Handler(BaseHTTPRequestHandler):
    def reply(self,body,kind):
        self.send_response(200)
        self.send_header("Content-Type",kind+"; charset=utf-8")
        self.send_header("Cache-Control","no-store")
        self.send_header("X-Frame-Options","DENY")
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        if self.path!="/" or self.headers.get("Host")!=self.server.address:
            return self.send_error(404)
        self.reply((ROOT/"index.html").read_bytes(),"text/html")

    def do_POST(self):
        if (self.path!="/api" or self.headers.get("Host")!=self.server.address
                or self.headers.get("Origin")!="http://"+self.server.address
                or self.headers.get("Content-Type")!="application/json"):
            return self.send_error(403)
        try:
            size = int(self.headers["Content-Length"])
            if not 0<size<=1000000:
                raise ValueError("请求过大")
            data = json.loads(self.rfile.read(size))
            with closing(sqlite3.connect(DATABASE)) as db:
                result = run(db,data)
        except OSError as exc:
            name = "本机模型" if data.get("action")=="ai" else ("GitHub 招聘月帖" if data.get("provider")=="weekly" else "Remotive")
            result = dict(error=f"{name} 连接失败，请检查网络或服务。{exc}")
        except Exception as exc:
            result = dict(error=str(exc) or "请检查输入和接口返回")
        self.reply(json.dumps(result).encode(),"application/json")


if __name__=="__main__":
    if "--demo" in sys.argv:
        DEMO = True
        session = tempfile.TemporaryDirectory(dir=ROOT, prefix=".demo-")
        DATABASE = Path(session.name) / "practice.sqlite3"
    DATABASE.parent.mkdir(exist_ok=True)
    with closing(sqlite3.connect(DATABASE)) as db:
        init(db)
    with ThreadingHTTPServer(("127.0.0.1",0),Handler) as server:
        server.address = "127.0.0.1:"+str(server.server_port)
        url = "http://"+server.address+"/"
        print("OfferPilot",url,flush=True)
        if "--no-browser" not in sys.argv:
            webbrowser.open(url)
        server.serve_forever()
