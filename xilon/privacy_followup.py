"""Owner-triggered restoration tracking; never merge or claim Play approval."""
import json
import os
import time
from xilon.account_guard import remediation_plan
from xilon.privacy_document_repair import restore
from xilon.privacy_online import audit

def init(store):
    store.db.execute("CREATE TABLE IF NOT EXISTS privacy_followups (incident TEXT, package TEXT, state TEXT NOT NULL, payload TEXT NOT NULL, due REAL NOT NULL, PRIMARY KEY(incident,package))")
    store.db.commit()

def start(store,incident,package,project):
    plan=remediation_plan(store,incident)
    if package not in plan["packages"] or not any(t["category"] in {"privacy","privacy_link"} for t in plan["tasks"]):
        raise ValueError("Incident de confidențialitate neasociat")
    repository=project(package)
    config=json.loads(os.getenv("XILON_PRIVACY_RESTORATIONS","{}")).get(package,{})
    payload={"repository":repository,"path":config.get("path"),"approved_commit":config.get("approved_commit")}
    init(store)
    with store.db:
        store.db.execute("INSERT INTO privacy_followups VALUES(?,?,'starting',?,?)",(incident,package,json.dumps(payload),time.time()))
    try:
        result=restore(package,repository)
        payload["restoration"]=result
        state="awaiting_deployment"
    except Exception as exc:
        payload["error"]=type(exc).__name__
        state="reconciliation_required"
    with store.db:
        store.db.execute("UPDATE privacy_followups SET state=?,payload=?,due=? WHERE incident=? AND package=?",(state,json.dumps(payload),time.time()+900,incident,package))
    return {"incident":incident,"package":package,"state":state,**payload,"publication_authorized":False}

def tick(store,project):
    init(store)
    events=[]
    rows=store.db.execute("SELECT incident,package,payload FROM privacy_followups WHERE state='awaiting_deployment' AND due<=? LIMIT 3",(time.time(),)).fetchall()
    for incident,package,raw in rows:
        payload=json.loads(raw)
        state="awaiting_deployment"
        try:
            repository=project(package)
            if repository!=payload["repository"]:
                raise ValueError("Repository modificat")
            from xilon.developer import Developer
            approved=Developer(repository).read(payload["path"],payload["approved_commit"])
            result=audit(package,repository,payload["path"])
            payload["last_check"]=result
            if result.get("normalized_text_equal") is True and result.get("policy_blob_sha")==approved["sha"]:
                state="approved_snapshot_online"
        except Exception as exc:
            payload["last_error"]=type(exc).__name__
        with store.db:
            store.db.execute("UPDATE privacy_followups SET state=?,payload=?,due=? WHERE incident=? AND package=?",(state,json.dumps(payload),time.time()+3600,incident,package))
        if state!="awaiting_deployment":
            events.append({"incident":incident,"package":package,"state":state,"play_approved":False,"publication_authorized":False})
    return events
