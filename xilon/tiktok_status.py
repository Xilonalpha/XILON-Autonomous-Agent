"""Resolve inbox upload status without confusing publish IDs with video IDs."""
import os
import json
import requests
from xilon.media_publish import init

def inspect(store,key):
    init(store)
    row=store.db.execute("SELECT platform,state,payload FROM media_uploads WHERE id=?",(key,)).fetchone()
    if not row or row["platform"]!="tiktok" or row["state"]!="inbox_uploaded":
        raise ValueError("Upload TikTok absent")
    if any("tiktok" not in os.getenv(v,"").split(",") for v in ("XILON_ANALYTICS_ENABLED","XILON_SOCIAL_NO_COST_CONFIRMED")):
        raise ValueError("Acces neautorizat")
    payload=json.loads(row["payload"])
    response=requests.post("https://open.tiktokapis.com/v2/post/publish/status/fetch/",headers={"Authorization":"Bearer "+os.environ["XILON_TIKTOK_TOKEN"]},json={"publish_id":payload["remote_id"]},timeout=30,allow_redirects=False)
    if not 200<=response.status_code<300:
        raise RuntimeError("Status TikTok indisponibil")
    data=response.json()
    if data.get("error",{}).get("code")!="ok":
        raise RuntimeError("Status TikTok neconfirmat")
    result=data["data"]
    return {"id":key,"remote_status":result.get("status"),"public_video_ids":result.get("publicaly_available_post_id",[]),"publication_verified":result.get("status")=="PUBLISH_COMPLETE"}
