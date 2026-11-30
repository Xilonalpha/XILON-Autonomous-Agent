import json
import time
from xilon.publisher import init
from xilon.release import inspect_tracks

def release_state(matches, version):
    if not matches:
        return "version_not_observed"
    if len(matches)!=1 or [str(v) for v in matches[0].get("versionCodes",[])]!=[str(version)]:
        return "ambiguous_release"
    return {"draft":"remote_draft","inProgress":"rollout_in_progress",
            "halted":"rollout_halted","completed":"track_release_completed"}.get(
                matches[0].get("status"),"unknown_track_state")

def observe(store,key):
    init(store)
    row=store.db.execute("SELECT payload,state FROM publication_plans WHERE id=?",(key,)).fetchone()
    if not row or row["state"]!="draft_submitted":
        raise ValueError("Versiune draft netransmisă")
    p=json.loads(row["payload"])
    data=inspect_tracks(p["package"])
    matches=[r for t in data["tracks"] if t.get("track")==p["track"]
             for r in t.get("releases",[]) if str(p["version_code"]) in [str(v) for v in r.get("versionCodes",[])]]
    return {"id":key,"package":p["package"],"version_code":p["version_code"],"track":p["track"],
            "track_state":release_state(matches,p["version_code"]),
            "observed_statuses":sorted({r.get("status","unknown") for r in matches}),
            "remote_version_observed":bool(matches),"matching_release_count":len(matches),"exact_version_release":len(matches)==1 and [str(v) for v in matches[0].get("versionCodes",[])]==[str(p["version_code"])],"review_approved":None,"review_status_available":False}

def tick(store):
    init(store)
    store.db.execute("CREATE TABLE IF NOT EXISTS release_observations (id TEXT PRIMARY KEY, payload TEXT NOT NULL, due REAL NOT NULL)")
    store.db.commit()
    now=time.time()
    rows=store.db.execute("""SELECT p.id,o.payload FROM publication_plans p
        LEFT JOIN release_observations o ON p.id=o.id WHERE p.state='draft_submitted'
        AND COALESCE(o.due,0)<=? ORDER BY COALESCE(o.due,0) LIMIT 2""",(now,)).fetchall()
    events=[]
    for row in rows:
        try:
            result=observe(store,row["id"])
            payload=json.dumps(result,sort_keys=True)
            if payload!=row["payload"]:
                events.append(result)
            delay=3600
        except Exception:
            payload=row["payload"] or "{}"
            delay=900
        with store.db:
            store.db.execute("INSERT INTO release_observations VALUES(?,?,?) ON CONFLICT(id) DO UPDATE SET payload=excluded.payload,due=excluded.due",(row["id"],payload,now+delay))
    return events
