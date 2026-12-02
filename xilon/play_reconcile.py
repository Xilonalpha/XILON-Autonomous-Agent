"""Read-only reconciliation of uncertain Play draft commits."""
import json
from xilon.publisher import init
from xilon.release import inspect_tracks

def observe(store,key):
    init(store)
    row=store.db.execute("SELECT payload,state FROM publication_plans WHERE id=?",(key,)).fetchone()
    if not row:
        raise ValueError("Plan absent")
    p=json.loads(row[0])
    tracks=inspect_tracks(p["package"])["tracks"]
    matching_tracks=[t for t in tracks if t.get("track")==p["track"]]
    if len(matching_tracks)>1:
        raise ValueError("Canal ambiguu")
    track=matching_tracks[0] if matching_tracks else None
    version=p.get("version_code")
    matches=[r for r in (track or {}).get("releases",[]) if version is not None and str(version) in [str(v) for v in r.get("versionCodes",[])]]
    return {"id":key,"local_state":row[1],"package":p["package"],"track":p["track"],"version_code":version,
            "matching_releases":matches,"remote_version_observed":bool(matches),
            "review_approved":None,"automatic_retry":False}


def confirm_draft(store,key):
    """Record observed remote draft, never infer review approval or retry a commit."""
    result=observe(store,key)
    if result["local_state"]!="reconciliation_required":
        raise ValueError("Planul nu necesită reconciliere")
    matches=result["matching_releases"]
    if len(matches)!=1 or matches[0].get("status")!="draft" or [str(v) for v in matches[0].get("versionCodes",[])]!=[str(result["version_code"])]:
        raise ValueError("Draftul exact nu este confirmat")
    with store.db:
        row=store.db.execute("SELECT payload FROM publication_plans WHERE id=? AND state='reconciliation_required'",(key,)).fetchone()
        if not row:
            raise ValueError("Stare modificată")
        payload=json.loads(row[0])
        if (payload.get("package")!=result["package"] or payload.get("track")!=result["track"]
            or str(payload.get("version_code"))!=str(result["version_code"])):
            raise ValueError("Versiune modificată")
        payload["reconciliation_evidence"]=result
        store.db.execute("UPDATE publication_plans SET state='draft_submitted',payload=? WHERE id=? AND state='reconciliation_required'",(json.dumps(payload),key))
    return {**result,"state":"draft_submitted","remote_write_performed":False}
