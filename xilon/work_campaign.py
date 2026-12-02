import json
import time
import uuid
from datetime import datetime
from xilon.work_marketing import LIMITS
from xilon.play import package_allowed

def init(store):
    store.db.execute("CREATE TABLE IF NOT EXISTS work_campaigns (id TEXT PRIMARY KEY, payload TEXT NOT NULL, due REAL NOT NULL, state TEXT NOT NULL)")
    store.db.commit()

def schedule(store,package,platform,when,text):
    package_allowed(package)
    if platform not in LIMITS or not isinstance(text,str) or not text.strip() or len(text)>LIMITS[platform]:
        raise ValueError("Postare invalidă")
    date=datetime.fromisoformat(when)
    if date.utcoffset() is None or not time.time()<date.timestamp()<time.time()+366*86400:
        raise ValueError("Data trebuie să fie viitoare, cu fus orar explicit")
    key=uuid.uuid4().hex
    payload={"package":package,"platform":platform,"text":text,"scheduled_at":date.isoformat()}
    init(store)
    with store.db:
        store.db.execute("INSERT INTO work_campaigns VALUES(?,?,?,'pending_approval')",(key,json.dumps(payload,ensure_ascii=False),date.timestamp()))
    return {"id":key,"state":"pending_approval",**payload,"published":False}

def transition(store,key,action):
    init(store)
    if action=="approve":
        sql="UPDATE work_campaigns SET state='approved' WHERE id=? AND state='pending_approval' AND due>?"
        args=(key,time.time())
    elif action=="cancel":
        sql="UPDATE work_campaigns SET state='cancelled' WHERE id=? AND state IN ('pending_approval','approved','ready')"
        args=(key,)
    else:
        raise ValueError("Acțiune invalidă")
    with store.db:
        if store.db.execute(sql,args).rowcount!=1:
            raise ValueError("Campanie absentă sau stare invalidă")
    return {"id":key,"state":"approved" if action=="approve" else "cancelled","published":False}

def recent(store):
    init(store)
    return [{"id":r[0],"state":r[1],**json.loads(r[2]),"published":r[1]=="published"} for r in store.db.execute("SELECT id,state,payload FROM work_campaigns ORDER BY due DESC LIMIT 20")]

def tick(store):
    init(store)
    with store.db:
        store.db.execute("UPDATE work_campaigns SET state='ready' WHERE state='approved' AND due<=?",(time.time(),))
    return [{"id":r[0],**json.loads(r[1]),"state":"ready","published":False} for r in store.db.execute("SELECT id,payload FROM work_campaigns WHERE state='ready' ORDER BY due LIMIT 20")]

def recover(store):
    """Call only under the exclusive worker lock at startup."""
    init(store)
    with store.db:
        rows=store.db.execute("SELECT id FROM work_campaigns WHERE state='publishing'").fetchall()
        store.db.execute("UPDATE work_campaigns SET state='reconciliation_required' WHERE state='publishing'")
    return [r[0] for r in rows]

def status(store,key):
    init(store)
    row=store.db.execute("SELECT payload,state FROM work_campaigns WHERE id=?",(key,)).fetchone()
    if not row:
        raise ValueError("Campanie absentă")
    return {"id":key,**json.loads(row[0]),"state":row[1],"published":True if row[1]=="published" else None if row[1] in ("publishing","reconciliation_required","creator_handoff") else False}


def prepare(store,package,language,platform,when,project):
    """Generate a campaign proposal; never approve or publish it."""
    import os
    from xilon.work_marketing import draft
    if os.getenv("XILON_WORK_CAMPAIGNS")!="1":
        raise ValueError("Campanii dezactivate")
    package_allowed(package)
    if platform not in LIMITS:
        raise ValueError("Platformă nesuportată")
    date=datetime.fromisoformat(when)
    if date.utcoffset() is None or not time.time()<date.timestamp()<time.time()+366*86400:
        raise ValueError("Data invalidă")
    proposal=draft(package,language,platform,project)
    if proposal.get("state")!="marketing_draft_unverified" or proposal.get("published") is not False:
        raise ValueError("Propunere invalidă")
    result=schedule(store,package,platform,when,proposal["text"])
    return {**result,"features_verified":False,"claims_source":"existing_listing","publication_authorized":False}
