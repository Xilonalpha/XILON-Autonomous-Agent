import uuid
import json
from xilon.developer import Developer
from xilon.repair import propose_repair
from xilon.ci_logs import failed_log

def initialize(store):
    store.db.execute("""CREATE TABLE IF NOT EXISTS repair_sessions (
        id TEXT PRIMARY KEY, repository TEXT NOT NULL, path TEXT NOT NULL,
        attempts INTEGER NOT NULL DEFAULT 0, seen TEXT NOT NULL DEFAULT '[]')""")
    store.db.commit()

def start(store, repository, path):
    Developer(repository).read(path)
    initialize(store)
    sid=uuid.uuid4().hex
    with store.db:
        store.db.execute("INSERT INTO repair_sessions(id,repository,path) VALUES(?,?,?)",(sid,repository,path))
    return {"session":sid,"limit":3}

def next_attempt(store, sid, run_id):
    initialize(store)
    row=store.db.execute("SELECT * FROM repair_sessions WHERE id=?",(sid,)).fetchone()
    if not row or row["attempts"]>=3:
        raise ValueError("Sesiune absentă sau limită atinsă")
    if not isinstance(run_id,int) or run_id<=0:
        raise ValueError("Run ID invalid")
    dev=Developer(row["repository"])
    run=dev.call("GET",f"/actions/runs/{run_id}")
    if run.get("status")!="completed" or run.get("conclusion")!="failure":
        raise ValueError("Execuția nu este un eșec finalizat")
    evidence=dev.failed_jobs(run_id)
    if not evidence["jobs"]:
        raise ValueError("Lipsesc joburile eșuate")
    jobs=dev.call('GET',f'/actions/runs/{run_id}/jobs',params={'per_page':100})
    logs=[failed_log(row['repository'],j['id']) for j in jobs['jobs'] if j.get('conclusion')=='failure'] if len(evidence['jobs'])<=3 else []
    if not logs or not any(log['matched'] for log in logs):
        raise ValueError('Nu există fragmente de eroare disponibile')
    seen=json.loads(row["seen"])
    if run_id in seen:
        raise ValueError("Execuție deja analizată")
    with store.db:
        changed=store.db.execute("UPDATE repair_sessions SET attempts=attempts+1,seen=? WHERE id=? AND attempts=?",(json.dumps(seen+[run_id]),sid,row["attempts"])).rowcount
        if changed!=1:
            raise RuntimeError("Sesiune modificată concurent")
    draft=propose_repair(row["repository"],row["path"],("Fragmente CI reale (posibil trunchiate): "+json.dumps(logs,ensure_ascii=False))[:4000])
    draft["session"]=sid
    draft["attempt"]=row["attempts"]+1
    draft["run_id"]=run_id
    return draft

def pipeline_retry_evidence(store, pipeline_id):
    """Collect evidence only from the exact failed repair commit."""
    from xilon.pipeline import init
    init(store)
    row = store.db.execute("SELECT * FROM pipelines WHERE id=?", (pipeline_id,)).fetchone()
    if not row or row["state"] != "ci_failed":
        raise ValueError("Pipeline fără eșec finalizat")
    evidence = json.loads(row["evidence"])
    observation = evidence.get("observation", {})
    run_id = observation.get("id")
    if type(run_id) is not int or run_id <= 0:
        raise ValueError("Execuție invalidă")
    dev = Developer(row["repository"])
    run = dev.call("GET", f"/actions/runs/{run_id}")
    if (run.get("head_sha") != evidence["commit"] or
        run.get("head_branch") != evidence["branch"] or
        run.get("event") != "workflow_dispatch" or
        run.get("status") != "completed" or run.get("conclusion") != "failure"):
        raise ValueError("Execuția nu corespunde pipeline-ului")
    data = dev.call("GET", f"/actions/runs/{run_id}/jobs", params={"per_page":100})
    jobs = [j for j in data["jobs"] if j.get("conclusion") == "failure"]
    logs = [failed_log(row["repository"], j["id"]) for j in jobs[:3]]
    if not any(log["matched"] for log in logs):
        raise ValueError("Nu există erori verificabile")
    return {"repository":row["repository"], "pipeline":pipeline_id,
            "run_id":run_id, "commit":evidence["commit"], "branch":evidence["branch"],
            "logs":logs, "partial":len(jobs)>3 or data.get("total_count",0)>100,
            "state":"retry_evidence_ready", "release_authorized":False}
