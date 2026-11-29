import os
import json
import base64
import hashlib
from io import BytesIO

MAX_BYTES=8*1024*1024
MAX_PIXELS=16000000

def inspect_image(data):
    from PIL import Image
    if not 0<len(data)<=MAX_BYTES:
        raise ValueError("Imagine prea mare sau goală")
    with Image.open(BytesIO(data)) as image:
        width,height=image.size
        if width*height>MAX_PIXELS or image.format not in ("PNG","JPEG","WEBP"):
            raise ValueError("Format sau dimensiune nesuportată")
        fmt=image.format
        image.verify()
    return {"width":width,"height":height,"format":fmt,"sha256":hashlib.sha256(data).hexdigest(),
            "semantic_analysis_verified":False}

def attachment(store,incident_id,index,include_bytes=False):
    from google.oauth2.credentials import Credentials
    from googleapiclient.discovery import build
    row=store.db.execute("SELECT assessment FROM play_incidents WHERE id=?",(incident_id,)).fetchone()
    if not row:
        raise ValueError("Incident absent")
    items=json.loads(row[0]).get("attachments",[])
    if not 0<=index<len(items):
        raise ValueError("Index invalid")
    item=items[index]
    if item.get("mime") not in ("image/png","image/jpeg","image/webp") or not item.get("attachment_id") or not 0<item.get("size",0)<=MAX_BYTES:
        raise ValueError("Atașament nesuportat")
    creds=Credentials.from_authorized_user_info(json.loads(os.environ["XILON_GMAIL_CREDENTIALS"]),["https://www.googleapis.com/auth/gmail.readonly"])
    api=build("gmail","v1",credentials=creds,cache_discovery=False)
    response=api.users().messages().attachments().get(userId="me",messageId=incident_id,id=item["attachment_id"]).execute()
    encoded=response["data"]
    if len(encoded)>MAX_BYTES*2:
        raise ValueError("Atașament prea mare")
    data=base64.urlsafe_b64decode(encoded+"="*(-len(encoded)%4))
    evidence={"incident":incident_id,"filename":item["filename"],**inspect_image(data)}
    return (evidence,data) if include_bytes else evidence
