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
            previous=json.loads(row["payload"] or "{}")
            comparable={k:v for k,v in previous.items() if k not in ("observed_at","observation_error","last_attempt_at")}
            if result!=comparable or previous.get("observation_error"):
                events.append(result)
            payload=json.dumps({**result,"observed_at":now,"last_attempt_at":now},sort_keys=True)
            delay=3600
        except Exception as exc:
            previous=json.loads(row["payload"] or "{}")
            error=type(exc).__name__
            if previous.get("observation_error")!=error:
                events.append({"id":row["id"],"state":"observation_failed","error":error,"review_approved":None})
            payload=json.dumps({**previous,"observation_error":error,"last_attempt_at":now},sort_keys=True)
            delay=900
        with store.db:
            store.db.execute("INSERT INTO release_observations VALUES(?,?,?) ON CONFLICT(id) DO UPDATE SET payload=excluded.payload,due=excluded.due",(row["id"],payload,now+delay))
    return events

def observation_health(observation,now):
    if not observation:
        return "not_observed"
    if observation.get("observation_error"):
        return "observation_failed"
    observed=observation.get("observed_at")
    if type(observed) not in (int,float) or observed>now or now-observed>7200:
        return "stale"
    return "recent"


def dashboard(store):
    """Report persisted observations separately from live review decisions."""
    init(store)
    store.db.execute("CREATE TABLE IF NOT EXISTS release_observations (id TEXT PRIMARY KEY, payload TEXT NOT NULL, due REAL NOT NULL)")
    rows=store.db.execute("""SELECT p.id,p.payload,p.state,o.payload AS observation,o.due
        FROM publication_plans p LEFT JOIN release_observations o ON p.id=o.id
        ORDER BY p.rowid DESC LIMIT 50""").fetchall()
    result=[]
    for row in rows:
        p=json.loads(row["payload"])
        observation=json.loads(row["observation"] or "{}")
        result.append({"id":row["id"],"package":p["package"],"track":p["track"],
                       "version_code":p.get("version_code"),"local_state":row["state"],
                       "last_observation":observation or None,
                       "observation_health":observation_health(observation,time.time()),
                       "next_check_at":row["due"],"review_approved":None,
                       "review_status_available":False})
    return {"releases":result,"scope":"latest_50_plans","live_check":False}
