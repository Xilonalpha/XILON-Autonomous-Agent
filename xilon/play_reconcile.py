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
    track=next((t for t in tracks if t.get("track")==p["track"]),None)
    version=p.get("version_code")
    matches=[r for r in (track or {}).get("releases",[]) if version is not None and str(version) in [str(v) for v in r.get("versionCodes",[])]]
    return {"id":key,"local_state":row[1],"track":p["track"],"version_code":version,
            "matching_releases":matches,"remote_version_observed":bool(matches),
            "review_approved":None,"automatic_retry":False}
