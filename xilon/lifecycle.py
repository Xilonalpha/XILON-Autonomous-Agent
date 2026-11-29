"""Link observed release evidence to marketing drafts, never to automatic posts."""
import time
from xilon.review_monitor import observe
from xilon.marketing import prepare,get

def init(store):
    store.db.execute("""CREATE TABLE IF NOT EXISTS lifecycle_campaigns (
        release_id TEXT PRIMARY KEY, campaign TEXT, state TEXT NOT NULL, updated REAL NOT NULL)""")
    store.db.commit()

def prepare_campaign(store,key,language,platforms):
    evidence=observe(store,key)
    if evidence["track"]!="production" or not evidence["remote_version_observed"] or evidence["observed_statuses"]!=["completed"]:
        raise ValueError("Versiunea de producție nu este observată ca finalizată")
    if evidence.get("exact_version_release") is not True:
        raise ValueError("Versiune ambiguă în canalul de producție")
    init(store)
    with store.db:
        if store.db.execute("INSERT OR IGNORE INTO lifecycle_campaigns VALUES(?,NULL,'preparing',?)",(key,time.time())).rowcount!=1:
            raise ValueError("Campanie deja asociată sau necesită reconciliere")
    try:
        campaign=prepare(store,evidence["package"],language,platforms)
        with store.db:
            store.db.execute("UPDATE lifecycle_campaigns SET campaign=?,state='draft',updated=? WHERE release_id=?",(campaign["id"],time.time(),key))
    except Exception:
        with store.db:
            store.db.execute("UPDATE lifecycle_campaigns SET state='reconciliation_required',updated=? WHERE release_id=?",(time.time(),key))
        raise
    return {"release":evidence,"campaign":campaign,"publication_authorized":False,"public_availability_verified":False}

def status(store,key):
    init(store)
    row=store.db.execute("SELECT * FROM lifecycle_campaigns WHERE release_id=?",(key,)).fetchone()
    if not row:
        raise ValueError("Asociere absentă")
    result=dict(row)
    if row["campaign"]:
        result["campaign_details"]=get(store,row["campaign"])
    return result
