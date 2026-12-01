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
