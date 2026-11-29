"""Instagram Reels via a configured public HTTPS media origin."""
import os
import re
import requests
from urllib.parse import urlsplit

def configuration():
    account=os.environ["XILON_INSTAGRAM_ACCOUNT"]
    version=os.environ["XILON_META_API_VERSION"]
    origin=os.environ["XILON_MEDIA_PUBLIC_ORIGIN"].rstrip("/")
    parsed=urlsplit(origin)
    if not account.isdigit() or not re.fullmatch(r"v\d+\.\d+",version):
        raise ValueError("Configurație Instagram invalidă")
    if parsed.scheme!="https" or not parsed.hostname or parsed.username or parsed.password or parsed.query or parsed.fragment:
        raise ValueError("Origine media HTTPS invalidă")
    return f"https://graph.facebook.com/{version}/{account}",origin

def call(method,url,**kwargs):
    response=requests.request(method,url,headers={"Authorization":"Bearer "+os.environ["XILON_INSTAGRAM_TOKEN"]},timeout=30,allow_redirects=False,**kwargs)
    response.raise_for_status()
    if not 200<=response.status_code<300:
        raise RuntimeError("Răspuns Instagram invalid")
    return response.json()

def create(path,payload):
    base,origin=configuration()
    url=origin+"/"+path.name
    # Check that the externally hosted bytes match the approved local file.
    import hashlib
    digest=hashlib.sha256()
    total=0
    with requests.get(url,stream=True,timeout=(10,30),allow_redirects=False) as response:
        if response.status_code!=200:
            raise ValueError("Material public inaccesibil")
        for chunk in response.iter_content(65536):
            total+=len(chunk)
            if total>32*1024*1024:
                raise ValueError("Material prea mare")
            digest.update(chunk)
    if digest.hexdigest()!=payload["sha256"]:
        raise ValueError("Material public diferit")
    data=call("POST",base+"/media",data={"media_type":"REELS","video_url":url,"caption":payload["description"]})
    identifier=data.get("id")
    if not identifier or not str(identifier).isdigit():
        raise RuntimeError("Container neconfirmat")
    return {"remote_id":str(identifier),"state":"container_created"}

def publish(store,key):
    from xilon.media_publish import init
    from xilon.marketing import get
    import json,time
    init(store)
    row=store.db.execute("SELECT * FROM media_uploads WHERE id=? AND platform='instagram'",(key,)).fetchone()
    if not row or row["state"]!="container_created":
        raise ValueError("Container indisponibil")
    if any("instagram" not in os.getenv(var,"").split(",") for var in ("XILON_SOCIAL_ENABLED","XILON_SOCIAL_NO_COST_CONFIRMED")):
        raise ValueError("Platformă neautorizată")
    payload=json.loads(row["payload"])
    if time.time()-payload["created"]>86400:
        raise ValueError("Autorizare expirată")
    campaign=get(store,row["campaign"])
    if campaign["state"]!="approved" or campaign["posts"].get("instagram")!=payload["description"]:
        raise ValueError("Aprobarea campaniei s-a schimbat")
    base,_=configuration()
    identifier=payload["remote_id"]
    if not isinstance(identifier,str) or not identifier.isdigit():
        raise ValueError("Container invalid")
    version=os.environ["XILON_META_API_VERSION"]
    status=call("GET",f"https://graph.facebook.com/{version}/{identifier}",params={"fields":"status_code"})
    if status.get("status_code")!="FINISHED":
        return {"id":key,"state":"container_created","processing":status.get("status_code"),"publicly_published":False}
    with store.db:
        if store.db.execute("UPDATE media_uploads SET state='executing' WHERE id=? AND state='container_created'",(key,)).rowcount!=1:
            raise ValueError("Conflict publicare")
    try:
        result=call("POST",base+"/media_publish",data={"creation_id":identifier})
        if not str(result.get("id","")).isdigit():
            raise RuntimeError("Publicare neconfirmată")
    except Exception:
        with store.db:
            store.db.execute("UPDATE media_uploads SET state='reconciliation_required' WHERE id=?",(key,))
        raise
    payload["published_id"]=str(result["id"])
    with store.db:
        store.db.execute("UPDATE media_uploads SET state='published',payload=? WHERE id=?",(json.dumps(payload),key))
    return {"id":key,"state":"published","remote_id":payload["published_id"],"publicly_published":True}
