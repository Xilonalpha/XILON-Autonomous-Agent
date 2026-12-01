import json
import os
import re
import requests
from xilon.work_campaign import init
from xilon.play import package_allowed

def publish(store,key):
    if os.getenv("XILON_WORK_FACEBOOK_WRITE")!="1":
        raise ValueError("Publicarea Facebook dezactivată")
    init(store)
    row=store.db.execute("SELECT payload,state FROM work_campaigns WHERE id=?",(key,)).fetchone()
    if not row or row[1]!="ready":
        raise ValueError("Campanie indisponibilă")
    p=json.loads(row[0])
    package_allowed(p["package"])
    if p["platform"]!="facebook":
        raise ValueError("Platformă nesuportată")
    page=json.loads(os.environ["XILON_FACEBOOK_PAGES"]).get(p["package"])
    version=os.environ["XILON_FACEBOOK_GRAPH_VERSION"]
    if not isinstance(page,str) or not re.fullmatch(r"[0-9]+",page) or not re.fullmatch(r"v[0-9]+\.[0-9]+",version):
        raise ValueError("Configurare Facebook invalidă")
    token=json.loads(os.environ["XILON_FACEBOOK_PAGE_TOKENS"])[page]
    base="https://graph.facebook.com/"+version+"/"
    headers={"Authorization":"Bearer "+token}
    with store.db:
        if store.db.execute("UPDATE work_campaigns SET state='publishing' WHERE id=? AND state='ready'",(key,)).rowcount!=1:
            raise ValueError("Campanie ocupată")
    try:
        response=requests.post(base+page+"/feed",headers=headers,data={"message":p["text"]},timeout=30,allow_redirects=False)
        if not 200<=response.status_code<300:
            raise RuntimeError("Facebook publication HTTP error")
        remote=response.json()["id"]
        if not isinstance(remote,str) or not re.fullmatch(r"[0-9]+(?:_[0-9]+)?",remote):
            raise ValueError("ID postare invalid")
        p["remote_id"]=remote
        with store.db:
            store.db.execute("UPDATE work_campaigns SET payload=? WHERE id=?",(json.dumps(p),key))
        check=requests.get(base+remote,headers=headers,params={"fields":"id,message,permalink_url"},timeout=30,allow_redirects=False)
        if not 200<=check.status_code<300:
            raise RuntimeError("Facebook readback HTTP error")
        result=check.json()
        if result.get("id")!=remote or result.get("message")!=p["text"]:
            raise ValueError("Verificare postare eșuată")
    except Exception:
        with store.db:
            store.db.execute("UPDATE work_campaigns SET state='reconciliation_required' WHERE id=?",(key,))
        raise RuntimeError("Publicare incertă; verificare manuală necesară") from None
    with store.db:
        store.db.execute("UPDATE work_campaigns SET state='published' WHERE id=?",(key,))
    return {"id":key,"remote_id":remote,"state":"published","published":True,"readback_verified":True}
