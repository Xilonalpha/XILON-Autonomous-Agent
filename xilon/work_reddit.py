import json
import os
import re
import requests
from xilon.play import package_allowed

def publish(store,key,p):
    if os.getenv("XILON_WORK_REDDIT_WRITE")!="1":
        raise ValueError("Publicarea Reddit dezactivată")
    package_allowed(p["package"])
    config=json.loads(os.environ["XILON_REDDIT_TARGETS"])[p["package"]]
    community=config["subreddit"]
    title=config["title"]
    if not re.fullmatch(r"[A-Za-z0-9_]{3,21}",community) or not isinstance(title,str) or not title.strip() or len(title)>300:
        raise ValueError("Destinație Reddit invalidă")
    token=json.loads(os.environ["XILON_REDDIT_USER_TOKENS"])[p["package"]]
    headers={"Authorization":"Bearer "+token,"User-Agent":os.environ["XILON_REDDIT_USER_AGENT"]}
    with store.db:
        if store.db.execute("UPDATE work_campaigns SET state='publishing' WHERE id=? AND state='ready'",(key,)).rowcount!=1:
            raise ValueError("Campanie ocupată")
    try:
        response=requests.post("https://oauth.reddit.com/api/submit",headers=headers,data={"api_type":"json","kind":"self","sr":community,"title":title,"text":p["text"],"resubmit":"false"},timeout=30,allow_redirects=False)
        if not 200<=response.status_code<300:
            raise RuntimeError("Reddit HTTP error")
        result=response.json()["json"]
        if result.get("errors"):
            raise ValueError("Reddit a respins postarea")
        remote=result["data"]["name"]
        if not re.fullmatch(r"t3_[a-z0-9]+",remote):
            raise ValueError("ID Reddit invalid")
        p["remote_id"]=remote
        p["subreddit"]=community
        p["title"]=title
        with store.db:
            store.db.execute("UPDATE work_campaigns SET payload=? WHERE id=?",(json.dumps(p),key))
        check=requests.get("https://oauth.reddit.com/api/info",headers=headers,params={"id":remote},timeout=30,allow_redirects=False)
        if not 200<=check.status_code<300:
            raise RuntimeError("Reddit readback HTTP error")
        rows=check.json()["data"]["children"]
        if len(rows)!=1:
            raise ValueError("Postare absentă")
        data=rows[0]["data"]
        if data.get("name")!=remote or data.get("subreddit","").lower()!=community.lower() or data.get("title")!=title or data.get("selftext")!=p["text"] or data.get("removed_by_category"):
            raise ValueError("Verificare Reddit eșuată")
    except Exception:
        with store.db:
            store.db.execute("UPDATE work_campaigns SET state='reconciliation_required' WHERE id=?",(key,))
        raise RuntimeError("Publicare incertă; verificare manuală necesară") from None
    with store.db:
        store.db.execute("UPDATE work_campaigns SET state='published' WHERE id=?",(key,))
    return {"id":key,"remote_id":remote,"state":"published","published":True,"readback_verified":True}
