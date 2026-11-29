import json
import re
from xilon.batch_repair import apply
from xilon.ci import dispatch, runs

def init(store):
    store.db.execute("""CREATE TABLE IF NOT EXISTS pipelines (
        id TEXT PRIMARY KEY, repository TEXT NOT NULL, workflow TEXT NOT NULL,
        state TEXT NOT NULL, evidence TEXT NOT NULL)""")
    store.db.commit()

def launch(store, job_id, workflow):
    if not re.fullmatch(r"[a-f0-9]{32}",job_id):
        raise ValueError("ID invalid")
    init(store)
    row=store.db.execute("SELECT result FROM jobs WHERE id=? AND state='done'",(job_id,)).fetchone()
    if not row:
        raise ValueError("Propunere absentă")
    draft=json.loads(row[0])
    if draft.get("state")!="batch_draft_unverified":
        raise ValueError("Propunere batch necesară")
    import os
    repository=draft["repository"]
    if repository+":"+workflow not in os.environ.get("XILON_WORKFLOWS","").split(","):
        raise ValueError("Workflow neautorizat")
    with store.db:
        store.db.execute("INSERT INTO pipelines VALUES(?,?,?,'applying','{}')",(job_id,repository,workflow))
    result=apply(store,job_id)
    with store.db:
        store.db.execute("UPDATE pipelines SET state='dispatching', evidence=? WHERE id=?",(json.dumps(result),job_id))
    build=dispatch(repository,workflow,result["branch"])
    result["build"]=build
    with store.db:
        store.db.execute("UPDATE pipelines SET state='waiting_ci', evidence=? WHERE id=?",(json.dumps(result),job_id))
    return {**result,"pipeline":job_id,"state":"waiting_ci"}

def inspect(store, job_id):
    init(store)
    row=store.db.execute("SELECT * FROM pipelines WHERE id=?",(job_id,)).fetchone()
    if not row:
        raise ValueError("Pipeline absent")
    result=json.loads(row["evidence"])
    if row["state"] in ("ci_passed","ci_failed"):
        return {"pipeline":job_id,"state":row["state"],"observation":result.get("observation"),"release_authorized":False}
    if row["state"] not in ("waiting_ci","ci_observed"):
        return {"pipeline":job_id,"state":row["state"],"manual_reconciliation":True}
    from xilon.developer import Developer
    dev=Developer(row["repository"])
    from urllib.parse import quote
    data=dev.call("GET","/actions/workflows/"+quote(row["workflow"],safe="")+"/runs",params={"branch":result["branch"],"event":"workflow_dispatch","per_page":30})
    matches=[r for r in data["workflow_runs"] if r["head_sha"]==result["commit"] and r.get("head_branch")==result["branch"] and r.get("event")=="workflow_dispatch"]
    if not matches:
        return {"pipeline":job_id,"state":"waiting_ci"}
    latest=max(matches,key=lambda r:r["id"])
    observation={k:latest.get(k) for k in ("id","status","conclusion","html_url","head_sha")}
    result["observation"]=observation
    state = ("ci_passed" if observation["conclusion"]=="success" else "ci_failed") if observation["status"]=="completed" else "waiting_ci"
    with store.db:
        store.db.execute("UPDATE pipelines SET state=?, evidence=? WHERE id=?",(state,json.dumps(result),job_id))
    return {"pipeline":job_id,"state":state,"observation":observation,"release_authorized":False}
