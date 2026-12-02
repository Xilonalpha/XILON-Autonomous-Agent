import json
import os
import re
from urllib.parse import urlsplit
import requests
from xilon.work_campaign import init
from xilon.play import package_allowed

def api(package,path,body):
    package_allowed(package)
    token=json.loads(os.environ["XILON_TIKTOK_USER_TOKENS"])[package]
    response=requests.post("https://open.tiktokapis.com/v2/"+path,headers={"Authorization":"Bearer "+token},json=body,timeout=30,allow_redirects=False)
    if not 200<=response.status_code<300:
        raise RuntimeError("TikTok HTTP "+str(response.status_code))
    result=response.json()
    if result.get("error",{}).get("code")!="ok":
        raise RuntimeError("TikTok API error")
    return result["data"]

def attach(store,key,url):
    parsed=urlsplit(url)
    hosts=os.environ.get("XILON_TIKTOK_MEDIA_HOSTS","").split(",")
    if parsed.scheme!="https" or parsed.hostname not in hosts or parsed.username or parsed.password or parsed.query or parsed.fragment or parsed.port not in (None,443):
        raise ValueError("URL media neautorizat")
    init(store)
    with store.db:
        row=store.db.execute("SELECT payload FROM work_campaigns WHERE id=? AND state='pending_approval'",(key,)).fetchone()
        if not row:
            raise ValueError("Campanie indisponibilă")
        p=json.loads(row[0])
        if p["platform"]!="tiktok":
            raise ValueError("Platformă invalidă")
        p["video_url"]=url
        if store.db.execute("UPDATE work_campaigns SET payload=? WHERE id=? AND state='pending_approval'",(json.dumps(p),key)).rowcount!=1:
            raise ValueError("Campanie modificată")
    return {"id":key,"state":"pending_approval","video_url":url,"published":False}

def handoff(store,key,p):
    if os.getenv("XILON_WORK_TIKTOK_UPLOAD")!="1":
        raise ValueError("Transfer TikTok dezactivat")
    if not p.get("video_url"):
        raise ValueError("Video neatașat înainte de aprobare")
    with store.db:
        if store.db.execute("UPDATE work_campaigns SET state='publishing' WHERE id=? AND state='ready'",(key,)).rowcount!=1:
            raise ValueError("Campanie ocupată")
    try:
        data=api(p["package"],"post/publish/inbox/video/init/",{"source_info":{"source":"PULL_FROM_URL","video_url":p["video_url"]}})
        remote=data["publish_id"]
        if not isinstance(remote,str) or not remote or len(remote)>256:
            raise ValueError("ID invalid")
        p["publish_id"]=remote
        with store.db:
            store.db.execute("UPDATE work_campaigns SET payload=?,state='creator_handoff' WHERE id=?",(json.dumps(p),key))
    except Exception:
        with store.db:
            store.db.execute("UPDATE work_campaigns SET state='reconciliation_required' WHERE id=?",(key,))
        raise RuntimeError("Transfer incert; nu reîncerca automat") from None
    return {"id":key,"state":"creator_handoff","publish_id":remote,"published":False,"creator_action_required":True}

def status(store,key):
    init(store)
    row=store.db.execute("SELECT payload,state FROM work_campaigns WHERE id=?",(key,)).fetchone()
    if not row or row[1]!="creator_handoff":
        raise ValueError("Transfer absent")
    p=json.loads(row[0])
    data=api(p["package"],"post/publish/status/fetch/",{"publish_id":p["publish_id"]})
    return {"id":key,"state":"creator_handoff","provider_status":data.get("status"),"public_post_ids":data.get("publicaly_available_post_id"),"published":None,"readback_verified":False}
