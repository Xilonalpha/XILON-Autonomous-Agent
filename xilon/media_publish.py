"""Explicitly approved media uploads, with immutable content fingerprints."""
import os
import json
import re
import hashlib
import time
from pathlib import Path
from xilon.marketing import get

def init(store):
    store.db.execute("""CREATE TABLE IF NOT EXISTS media_uploads (
        id TEXT PRIMARY KEY,campaign TEXT NOT NULL,platform TEXT NOT NULL,
        payload TEXT NOT NULL,state TEXT NOT NULL,UNIQUE(campaign,platform))""")
    store.db.commit()

def media_file(key):
    if not re.fullmatch(r"[a-f0-9]{32}",key):
        raise ValueError("ID invalid")
    root=Path(os.environ["XILON_MEDIA_DIR"]).resolve(strict=True)
    path=(root/(key+".mp4")).resolve(strict=True)
    if path.parent!=root or not path.is_file() or not 0<path.stat().st_size<=32*1024*1024:
        raise ValueError("Video invalid")
    return path,hashlib.sha256(path.read_bytes()).hexdigest()

def prepare(store,key,platform):
    import uuid
    if platform not in ("youtube","tiktok","instagram"):
        raise ValueError("Platformă video indisponibilă")
    campaign=get(store,key)
    if campaign["state"]!="approved" or platform not in campaign["posts"]:
        raise ValueError("Campanie neaprobată")
    path,digest=media_file(key)
    payload={"sha256":digest,"title":campaign["listing"]["title"][:100],
             "description":campaign["posts"][platform],"filename":path.name,
             "created":time.time(),"visibility":"private"}
    init(store)
    identifier=uuid.uuid4().hex
    with store.db:
        store.db.execute("INSERT INTO media_uploads VALUES(?,?,?,?,'prepared')",(identifier,key,platform,json.dumps(payload)))
    return {"id":identifier,**payload,"state":"prepared"}

def youtube(path,payload):
    from google.oauth2.credentials import Credentials
    from googleapiclient.discovery import build
    from googleapiclient.http import MediaFileUpload
    credentials=Credentials.from_authorized_user_info(json.loads(os.environ["XILON_YOUTUBE_CREDENTIALS"]),scopes=["https://www.googleapis.com/auth/youtube.upload"])
    api=build("youtube","v3",credentials=credentials,cache_discovery=False)
    response=api.videos().insert(part="snippet,status",body={"snippet":{"title":payload["title"],"description":payload["description"]},"status":{"privacyStatus":"private"}},media_body=MediaFileUpload(str(path),mimetype="video/mp4",resumable=True)).execute(num_retries=0)
    if not response.get("id"):
        raise RuntimeError("Confirmare YouTube absentă")
    return {"remote_id":response["id"],"state":"private_uploaded"}

def tiktok(path,payload):
    import requests
    headers={"Authorization":"Bearer "+os.environ["XILON_TIKTOK_TOKEN"]}
    size=path.stat().st_size
    # Inbox upload, not direct posting. Creator must complete publication.
    response=requests.post("https://open.tiktokapis.com/v2/post/publish/inbox/video/init/",headers=headers,json={"source_info":{"source":"FILE_UPLOAD","video_size":size,"chunk_size":size,"total_chunk_count":1}},timeout=30,allow_redirects=False)
    if not 200<=response.status_code<300:
        raise RuntimeError("Inițializare TikTok neconfirmată")
    data=response.json()
    if data.get("error",{}).get("code")!="ok":
        raise RuntimeError("Inițializare TikTok respinsă")
    from urllib.parse import urlsplit
    if not isinstance(data.get("data",{}).get("publish_id"),str) or not data["data"]["publish_id"]:
        raise RuntimeError("ID TikTok absent")
    upload=data["data"]["upload_url"]
    parsed=urlsplit(upload)
    if parsed.scheme!="https" or parsed.username or parsed.password or parsed.port not in (None,443) or not parsed.hostname or not parsed.hostname.endswith(".tiktokapis.com"):
        raise ValueError("Destinație upload neacceptată")
    with path.open("rb") as source:
        result=requests.put(upload,data=source,headers={"Content-Type":"video/mp4","Content-Length":str(size),"Content-Range":f"bytes 0-{size-1}/{size}"},timeout=120,allow_redirects=False)
    if not 200<=result.status_code<300:
        raise RuntimeError("Upload TikTok neconfirmat")
    return {"remote_id":data["data"]["publish_id"],"state":"inbox_uploaded"}

def execute(store,key):
    init(store)
    row=store.db.execute("SELECT * FROM media_uploads WHERE id=?",(key,)).fetchone()
    if not row or row["state"]!="prepared":
        raise ValueError("Upload indisponibil")
    platform=row["platform"]
    if any(platform not in os.getenv(var,"").split(",") for var in ("XILON_SOCIAL_ENABLED","XILON_SOCIAL_NO_COST_CONFIRMED")):
        raise ValueError("Platformă neautorizată")
    payload=json.loads(row["payload"])
    campaign=get(store,row["campaign"])
    if campaign["state"]!="approved" or campaign["posts"].get(platform)!=payload["description"] or campaign["listing"]["title"][:100]!=payload["title"]:
        raise ValueError("Aprobarea sau conținutul campaniei s-a schimbat")
    path,digest=media_file(row["campaign"])
    if digest!=payload["sha256"] or time.time()-payload["created"]>86400:
        raise ValueError("Material modificat sau aprobare expirată")
    with store.db:
        if store.db.execute("UPDATE media_uploads SET state='executing' WHERE id=? AND state='prepared'",(key,)).rowcount!=1:
            raise ValueError("Conflict upload")
    try:
        from xilon.instagram import create
        result={"youtube":youtube,"tiktok":tiktok,"instagram":create}[platform](path,payload)
    except Exception:
        with store.db:
            store.db.execute("UPDATE media_uploads SET state='reconciliation_required' WHERE id=?",(key,))
        raise
    with store.db:
        store.db.execute("UPDATE media_uploads SET state=?,payload=? WHERE id=?",(result["state"],json.dumps({**payload,**result}),key))
    return {"id":key,**result,"publicly_published":False}

def status(store,key):
    init(store)
    row=store.db.execute("SELECT * FROM media_uploads WHERE id=?",(key,)).fetchone()
    if not row:
        raise ValueError("Upload absent")
    return {"id":key,"platform":row["platform"],**json.loads(row["payload"]),"state":row["state"]}
