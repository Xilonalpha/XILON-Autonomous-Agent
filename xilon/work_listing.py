import json
import os
import time
import uuid
import re
from xilon.release import temporary_edit
from xilon.play import package_allowed

LIMITS={"title":30,"shortDescription":80,"fullDescription":4000}

def init(store):
    store.db.execute("CREATE TABLE IF NOT EXISTS work_listings (id TEXT PRIMARY KEY,payload TEXT NOT NULL,state TEXT NOT NULL)")
    store.db.commit()

def prepare(store,package,language,changes):
    package_allowed(package)
    if not re.fullmatch(r"[a-z]{2,3}(?:-[A-Za-z0-9]{2,8}){0,2}",language):
        raise ValueError("Limbă invalidă")
    if not isinstance(changes,dict) or not changes or not set(changes)<=set(LIMITS):
        raise ValueError("Câmpuri nepermise")
    for key,value in changes.items():
        if not isinstance(value,str) or not value.strip() or len(value)>LIMITS[key]:
            raise ValueError("Text invalid: "+key)
    with temporary_edit(package) as (edits,edit):
        before=edits.listings().get(packageName=package,editId=edit,language=language).execute()
    payload={"package":package,"language":language,"before":before,"changes":changes,"created":time.time()}
    key=uuid.uuid4().hex
    init(store)
    with store.db:
        store.db.execute("INSERT INTO work_listings VALUES(?,?,'prepared')",(key,json.dumps(payload)))
    return {"id":key,"state":"prepared",**payload,"published":False}

def execute(store,key,commit=False):
    if os.getenv("XILON_WORK_LISTING_WRITE")!="1":
        raise ValueError("Modificări listing dezactivate")
    init(store)
    row=store.db.execute("SELECT payload,state FROM work_listings WHERE id=?",(key,)).fetchone()
    expected="validated" if commit else "prepared"
    if not row or row[1]!=expected:
        raise ValueError("Plan absent sau stare invalidă")
    p=json.loads(row[0])
    if time.time()-p["created"]>86400:
        raise ValueError("Plan expirat")
    with store.db:
        if store.db.execute("UPDATE work_listings SET state='executing' WHERE id=? AND state=?",(key,expected)).rowcount!=1:
            raise ValueError("Plan ocupat")
    try:
        with temporary_edit(p["package"]) as (edits,edit):
            args={"packageName":p["package"],"editId":edit}
            listing=edits.listings()
            before=listing.get(**args,language=p["language"]).execute()
            if before!=p["before"]:
                raise ValueError("Listing modificat extern")
            listing.patch(**args,language=p["language"],body=p["changes"]).execute()
            after=listing.get(**args,language=p["language"]).execute()
            if any(after.get(k)!=v for k,v in p["changes"].items()):
                raise ValueError("Verificare valori eșuată")
            edits.validate(**args).execute()
            if commit:
                edits.commit(**args,changesNotSentForReview=True).execute()
        state="committed_not_sent_for_review" if commit else "validated"
        if commit:
            with temporary_edit(p["package"]) as (edits,edit):
                after=edits.listings().get(packageName=p["package"],editId=edit,language=p["language"]).execute()
                if any(after.get(k)!=v for k,v in p["changes"].items()):
                    raise ValueError("Verificare după commit eșuată")
    except Exception:
        with store.db:
            store.db.execute("UPDATE work_listings SET state=? WHERE id=?",("reconciliation_required" if commit else "validation_failed",key))
        raise
    with store.db:
        store.db.execute("UPDATE work_listings SET state=? WHERE id=?",(state,key))
    return {"id":key,"state":state,"published":False,"review_approved":False}
