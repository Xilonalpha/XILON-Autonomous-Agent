import json
import os
import re
import time
import requests
from xilon.work_campaign import init
from xilon.play import package_allowed

def collect(store,key):
    init(store)
    row=store.db.execute("SELECT payload,state FROM work_campaigns WHERE id=?",(key,)).fetchone()
    if not row or row[1]!="published":
        raise ValueError("Postare neverificată")
    p=json.loads(row[0])
    package_allowed(p["package"])
    remote=p["remote_id"]
    if p["platform"]=="x" and re.fullmatch(r"[0-9]+",remote):
        token=json.loads(os.environ["XILON_X_USER_TOKENS"])[p["package"]]
        url="https://api.x.com/2/tweets/"+remote
        params={"tweet.fields":"public_metrics"}
    elif p["platform"]=="facebook" and re.fullmatch(r"[0-9]+(?:_[0-9]+)?",remote):
        page=json.loads(os.environ["XILON_FACEBOOK_PAGES"])[p["package"]]
        version=os.environ["XILON_FACEBOOK_GRAPH_VERSION"]
        if not re.fullmatch(r"v[0-9]+\.[0-9]+",version):
            raise ValueError("Versiune invalidă")
        token=json.loads(os.environ["XILON_FACEBOOK_PAGE_TOKENS"])[page]
        url="https://graph.facebook.com/"+version+"/"+remote
        params={"fields":"id,shares,reactions.limit(0).summary(true),comments.limit(0).summary(true)"}
    else:
        raise ValueError("Platformă nesuportată")
    response=requests.get(url,headers={"Authorization":"Bearer "+token},params=params,timeout=30,allow_redirects=False)
    if not 200<=response.status_code<300:
        raise RuntimeError("Statistici indisponibile HTTP "+str(response.status_code))
    data=response.json()
    if p["platform"]=="x":
        data=data["data"]
        raw=data.get("public_metrics",{})
    else:
        raw={"shares":data.get("shares",{}).get("count"),"reactions":data.get("reactions",{}).get("summary",{}).get("total_count"),"comments":data.get("comments",{}).get("summary",{}).get("total_count")}
    if data.get("id")!=remote:
        raise ValueError("Identitate postare diferită")
    metrics={k:v for k,v in raw.items() if type(v) is int and v>=0}
    result={"id":key,"remote_id":remote,"platform":p["platform"],"observed_at":time.time(),"metrics":metrics,"partial":True}
    with store.db:
        store.db.execute("CREATE TABLE IF NOT EXISTS work_social_metrics (campaign TEXT, observed REAL, payload TEXT)")
        store.db.execute("INSERT INTO work_social_metrics VALUES(?,?,?)",(key,result["observed_at"],json.dumps(result)))
    return result


def monitor_init(store):
    init(store)
    with store.db:
        store.db.execute("CREATE TABLE IF NOT EXISTS work_social_metrics (campaign TEXT, observed REAL, payload TEXT)")
        store.db.execute("CREATE INDEX IF NOT EXISTS work_metrics_history ON work_social_metrics(campaign,observed)")
        store.db.execute("CREATE TABLE IF NOT EXISTS work_metrics_poll (campaign TEXT PRIMARY KEY, due REAL NOT NULL, error TEXT)")

def tick(store):
    if os.getenv("XILON_WORK_METRICS_MONITOR")!="1":
        return []
    monitor_init(store)
    now=time.time()
    rows=store.db.execute("SELECT c.id,c.payload FROM work_campaigns c LEFT JOIN work_metrics_poll p ON p.campaign=c.id WHERE c.state='published' AND (p.due IS NULL OR p.due<=?) ORDER BY COALESCE(p.due,0),c.id",(now,)).fetchall()
    for key,raw in rows:
        p=json.loads(raw)
        if p.get("platform") not in ("facebook","x"):
            continue
        try:
            result=collect(store,key)
            error=None
            due=now+21600
        except Exception as exc:
            error=type(exc).__name__
            due=now+3600
            result={"id":key,"state":"metrics_unavailable","error":error,"metrics":None}
        with store.db:
            store.db.execute("INSERT INTO work_metrics_poll VALUES(?,?,?) ON CONFLICT(campaign) DO UPDATE SET due=excluded.due,error=excluded.error",(key,due,error))
        return [result]
    return []

def history(store,key):
    monitor_init(store)
    row=store.db.execute("SELECT payload FROM work_campaigns WHERE id=?",(key,)).fetchone()
    if not row:
        raise ValueError("Campanie absentă")
    p=json.loads(row[0])
    package_allowed(p["package"])
    samples=[json.loads(r[0]) for r in store.db.execute("SELECT payload FROM work_social_metrics WHERE campaign=? ORDER BY observed DESC LIMIT 30",(key,))]
    poll=store.db.execute("SELECT due,error FROM work_metrics_poll WHERE campaign=?",(key,)).fetchone()
    delta={}
    if len(samples)>=2 and samples[0]["remote_id"]==samples[1]["remote_id"]:
        a,b=samples[0]["metrics"],samples[1]["metrics"]
        delta={k:a[k]-b[k] for k in a.keys()&b.keys()}
    return {"id":key,"package":p["package"],"samples":samples,"delta":delta,"next_check":poll[0] if poll else None,"last_error":poll[1] if poll else None,"partial":True}
