"""Durable owner-triggered handoff to a validated, unsubmitted Play draft."""
import json
import time
from xilon.remediation_release import prepare_release
from xilon.publisher import execute,status,init as init_publication_plans

def init(store):
    store.db.execute("""CREATE TABLE IF NOT EXISTS release_handoffs (
        remediation TEXT PRIMARY KEY, track TEXT NOT NULL, plan TEXT,
        state TEXT NOT NULL, updated REAL NOT NULL)""")
    store.db.commit()

def inspect(store,key):
    init(store)
    row=store.db.execute("SELECT * FROM release_handoffs WHERE remediation=?",(key,)).fetchone()
    if not row:
        raise ValueError("Transfer absent")
    result=dict(row)
    if result["plan"]:
        result["publication"]=status(store,result["plan"])
    result["publication_authorized"]=False
    return result

def verify_link(store,key,publication,track):
    from xilon.remediation_flow import status as flow_status
    from xilon.release_gate import check
    flow=flow_status(store,key)
    artifact=flow.get("artifact",{})
    validation=flow.get("validation",{})
    sha=artifact.get("sha256")
    if (flow["state"]!="validated" or not sha or publication.get("sha256")!=sha
        or publication.get("package")!=flow["package"] or publication.get("track")!=track
        or publication.get("filename")!=artifact.get("filename")
        or validation.get("sha256")!=sha or validation.get("pipeline")!=flow.get("pipeline")
        or validation.get("signature_verified") is not True
        or validation.get("state")!="temporary_edit_validated"
        or not validation.get("version_code")
        or str(publication.get("version_code"))!=str(validation["version_code"])):
        raise ValueError("Legătură remediere-publicare incompatibilă")
    evidence=check(store,flow["package"],artifact["filename"])
    if evidence.get("sha256")!=sha or evidence.get("pipeline")!=flow["pipeline"]:
        raise ValueError("Proveniență schimbată")


def validate_draft(store,key,track):
    init(store)
    init_publication_plans(store)
    with store.db:
        store.db.execute("BEGIN IMMEDIATE")
        existing=store.db.execute("SELECT plan,state FROM release_handoffs WHERE remediation=?",(key,)).fetchone()
        if existing and existing["plan"] and existing["state"] in ("validated","reconciliation_required"):
            linked=store.db.execute("SELECT state FROM publication_plans WHERE id=?",(existing["plan"],)).fetchone()
            if linked and linked["state"]=="cancelled":
                store.db.execute("DELETE FROM release_handoffs WHERE remediation=? AND plan=?",(key,existing["plan"]))
        if store.db.execute("INSERT OR IGNORE INTO release_handoffs VALUES(?,?,NULL,'preparing',?)",(key,track,time.time())).rowcount!=1:
            raise ValueError("Transfer existent; verifică starea")
    try:
        result=prepare_release(store,key,track)
        plan=result["publication_plan"]["id"]
        with store.db:
            store.db.execute("UPDATE release_handoffs SET plan=?,state='validating',updated=? WHERE remediation=?",(plan,time.time(),key))
        validated=execute(store,plan,submit=False)
        verify_link(store,key,status(store,plan),track)
        if validated["state"]!="validated":
            raise ValueError("Validare incompletă")
        with store.db:
            store.db.execute("UPDATE release_handoffs SET state='validated',updated=? WHERE remediation=?",(time.time(),key))
    except Exception:
        with store.db:
            store.db.execute("UPDATE release_handoffs SET state='reconciliation_required',updated=? WHERE remediation=?",(time.time(),key))
        raise
    return inspect(store,key)


def reconcile_validated(store,key):
    """Recover only a known linked, locally validated publication plan."""
    result=inspect(store,key)
    if result["state"]!="reconciliation_required" or not result.get("plan"):
        raise ValueError("Transfer fără dovadă suficientă")
    publication=result["publication"]
    from xilon.remediation_flow import status as flow_status
    flow=flow_status(store,key)
    if (flow["state"]!="validated" or publication["state"]!="validated"
        or publication["package"]!=flow["package"]
        or publication["filename"]!=flow["artifact"]["filename"]
        or publication["track"]!=result["track"]):
        raise ValueError("Dovezi incompatibile")
    verify_link(store,key,publication,result["track"])
    with store.db:
        if store.db.execute("UPDATE release_handoffs SET state='validated',updated=? WHERE remediation=? AND state='reconciliation_required' AND plan=?",(time.time(),key,result["plan"])).rowcount!=1:
            raise ValueError("Stare schimbată")
    return inspect(store,key)


def auto_tick(store):
    """Resume validated repairs into explicitly configured test-track drafts."""
    import os
    from xilon.remediation_flow import init as init_flows
    if os.getenv("XILON_AUTO_HANDOFF","0")!="1":
        return []
    tracks=json.loads(os.getenv("XILON_AUTO_HANDOFF_TRACKS","{}"))
    if not isinstance(tracks,dict):
        raise ValueError("Configurare canale invalidă")
    init_flows(store)
    init(store)
    rows=store.db.execute("""SELECT f.id,f.payload FROM remediation_flows f
        LEFT JOIN release_handoffs h ON h.remediation=f.id
        WHERE f.state='validated' AND h.remediation IS NULL ORDER BY f.due""").fetchall()
    for row in rows:
        flow=json.loads(row["payload"])
        track=tracks.get(flow["package"])
        if track not in ("internal","alpha","beta"):
            continue
        if time.time()-flow["created"]>7*86400:
            continue
        try:
            result=validate_draft(store,row["id"],track)
            return [{"id":row["id"],"state":"draft_validated","handoff":result,
                     "published":False,"review_approved":False}]
        except Exception as exc:
            return [{"id":row["id"],"state":"handoff_failed","error":type(exc).__name__,
                     "published":False}]
    return []


def auto_submit_draft(store):
    """Persist validated test drafts remotely; never claim review submission."""
    import os
    if os.getenv("XILON_AUTO_SUBMIT_DRAFT","0")!="1":
        return []
    tracks=json.loads(os.getenv("XILON_AUTO_HANDOFF_TRACKS","{}"))
    init(store)
    init_publication_plans(store)
    rows=store.db.execute("""SELECT h.remediation,h.plan,p.payload
        FROM release_handoffs h JOIN publication_plans p ON p.id=h.plan
        WHERE h.state='validated' AND p.state='validated' ORDER BY h.updated""").fetchall()
    for row in rows:
        p=json.loads(row["payload"])
        if p["track"] not in ("internal","alpha","beta") or tracks.get(p["package"])!=p["track"]:
            continue
        if time.time()-p["created"]>86400:
            continue
        with store.db:
            if store.db.execute("UPDATE release_handoffs SET state='submitting_draft',updated=? WHERE remediation=? AND state='validated'",(time.time(),row["remediation"])).rowcount!=1:
                continue
        try:
            verify_link(store,row["remediation"],p,p["track"])
            result=execute(store,row["plan"],submit=True)
            if result["state"]!="draft_submitted":
                raise ValueError("Draft neconfirmat")
            state="draft_submitted"
        except Exception as exc:
            result={"error":type(exc).__name__}
            state="reconciliation_required"
        with store.db:
            store.db.execute("UPDATE release_handoffs SET state=?,updated=? WHERE remediation=?",(state,time.time(),row["remediation"]))
        return [{"id":row["remediation"],"state":state,"result":result,
                 "review_requested":False,"published":False}]
    return []
