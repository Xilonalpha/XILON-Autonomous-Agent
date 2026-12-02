import os
from xilon.account_guard import records
from xilon.remediation_queue import launch_portfolio

def launch(store,incident,package,project):
    if os.getenv("XILON_WORK_REPAIR")!="1":
        raise ValueError("Remedierea Work dezactivată")
    matches=[r for r in records(store) if r["id"]==incident and r.get("packages")==[package] and not r.get("evidence_partial",True) and r.get("assessment",{}).get("scope")=="application"]
    if len(matches)!=1:
        raise ValueError("Incident absent, ambiguu sau incomplet")
    project(package)
    return launch_portfolio(store,project,{incident},package_filter=package)


def prepare(store,incident,package,project):
    """Persist an exact repair proposal, never launch from model output."""
    import time,uuid
    if os.getenv("XILON_WORK_REPAIR")!="1":
        raise ValueError("Remedierea Work dezactivată")
    from xilon.remediation_router import diagnose
    decision=diagnose(store,incident,package,project)
    if decision["executor"]!="policy" or decision["state"]!="ready_for_owner_start":
        return decision
    key=uuid.uuid4().hex
    init(store)
    with store.db:
        store.db.execute("BEGIN IMMEDIATE")
        existing=store.db.execute("SELECT id FROM work_repair_plans WHERE incident=? AND package=? AND state='pending' AND created>=? ORDER BY created DESC LIMIT 1",(incident,package,time.time()-86400)).fetchone()
        if existing:
            key=existing[0]
        else:
            store.db.execute("INSERT INTO work_repair_plans VALUES(?,?,?,'pending',?)",(key,incident,package,time.time()))
    return {"id":key,"incident":incident,"package":package,"state":"pending_owner_approval","publication_authorized":False}

def init(store):
    store.db.execute("CREATE TABLE IF NOT EXISTS work_repair_plans (id TEXT PRIMARY KEY, incident TEXT NOT NULL, package TEXT NOT NULL, state TEXT NOT NULL, created REAL NOT NULL)")
    store.db.commit()

def approve(store,key,project):
    import time
    init(store)
    with store.db:
        row=store.db.execute("SELECT incident,package,created FROM work_repair_plans WHERE id=? AND state='pending'",(key,)).fetchone()
        if not row or time.time()-row[2]>86400:
            raise ValueError("Plan absent sau expirat")
        if store.db.execute("UPDATE work_repair_plans SET state='starting' WHERE id=? AND state='pending'",(key,)).rowcount!=1:
            raise ValueError("Plan deja preluat")
    try:
        result=launch(store,row[0],row[1],project)
        state="requested" if any(x.get("state")=="queued" for x in result["results"]) else "reconciliation_required"
    except Exception:
        with store.db:
            store.db.execute("UPDATE work_repair_plans SET state='reconciliation_required' WHERE id=?",(key,))
        raise
    with store.db:
        store.db.execute("UPDATE work_repair_plans SET state=? WHERE id=?",(state,key))
    return {"plan":key,"state":state,"result":result,"publication_authorized":False}
