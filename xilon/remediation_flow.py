import json
import time
import uuid
import os
from xilon.account_guard import remediation_plan, records
from xilon.policy_repair import draft
from xilon.pipeline import launch, inspect
from xilon.retry_controller import enable
from xilon.artifacts import inventory, download
from xilon.release_gate import validate

def init(store):
    store.db.execute("""CREATE TABLE IF NOT EXISTS remediation_flows (
        id TEXT PRIMARY KEY, payload TEXT NOT NULL, state TEXT NOT NULL, due REAL NOT NULL)""")
    store.db.commit()

def start(store,incident,package,workflow,artifact_name,project,gradle_confirmation=None):
    record=next((r for r in records(store) if r["id"]==incident),None)
    if not record or record.get("evidence_partial",True) or record.get("assessment",{}).get("scope")!="application" or record.get("packages")!=[package]:
        raise ValueError("Dovezi incomplete sau asociere ambiguă")
    plan=remediation_plan(store,incident)
    if package not in plan["packages"] or not plan["tasks"]:
        raise ValueError("Incident neasociat")
    if any(t["destination"]=="account_console" for t in plan["tasks"]):
        raise ValueError("Obligație juridică; necesită titular")
    from xilon.remediation_queue import SUPPORTED
    categories={t["category"] for t in plan["tasks"]}
    if gradle_confirmation is not None:
        from xilon.gradle_repair import notice_plan
        if categories!={"sdk"}:
            raise ValueError("Incident Gradle incompatibil")
        proposal=notice_plan(store,incident,package,project)
        if any(gradle_confirmation.get(k)!=proposal[v] for k,v in (("head","head"),("kind","kind"),("version","new"))):
            raise ValueError("Confirmare Gradle diferită")
    elif any(t["category"] not in SUPPORTED for t in plan["tasks"]):
        raise ValueError("Categorie fără executor de remediere")
    repo=project(package)
    if repo+":"+workflow not in os.getenv("XILON_WORKFLOWS","").split(","):
        raise ValueError("Workflow neautorizat")
    if not artifact_name or len(artifact_name)>200:
        raise ValueError("Nume artefact invalid")
    init(store)
    key=uuid.uuid4().hex
    payload={"created":time.time(),"incident":incident,"package":package,"workflow":workflow,"artifact_name":artifact_name,"repository":repo}
    if gradle_confirmation is not None:
        payload["gradle_confirmation"]={k:gradle_confirmation[k] for k in ("head","kind","version")}
    with store.db:
        store.db.execute("BEGIN IMMEDIATE")
        existing=store.db.execute("SELECT id,payload,state FROM remediation_flows WHERE state IN ('queued','waiting_ci','artifact_ready','launching','downloading','validating','reconciliation_required')").fetchall()
        for row in existing:
            old=json.loads(row["payload"])
            if old["package"]==package:
                raise ValueError("Există deja un flux activ sau nereconciliat pentru aplicație: "+row["id"])
        store.db.execute("INSERT INTO remediation_flows VALUES(?,?,'queued',?)",(key,json.dumps(payload),time.time()))
    return {"id":key,"state":"queued","publication_authorized":False}

def save(store,key,p,state,delay=0):
    with store.db:
        store.db.execute("UPDATE remediation_flows SET payload=?,state=?,due=? WHERE id=?",(json.dumps(p),state,time.time()+delay,key))

def tick(store,discovery):
    from xilon.ai import AIUnavailable
    init(store)
    rows=store.db.execute("SELECT * FROM remediation_flows WHERE state IN ('queued','waiting_ci','artifact_ready') AND due<=? ORDER BY due LIMIT 1",(time.time(),)).fetchall()
    events=[]
    for row in rows:
        key=row["id"]
        p=json.loads(row["payload"])
        state=row["state"]
        try:
            if time.time()-p.get("created",row["due"])>7*86400:
                raise ValueError("Flux expirat")
            if state=="queued":
                if "gradle_confirmation" in p:
                    from xilon.gradle_repair import notice_plan, draft as gradle_draft
                    from xilon.developer import Developer
                    c=p["gradle_confirmation"]
                    current=notice_plan(store,p["incident"],p["package"],lambda package:p["repository"])
                    if any(c[k]!=current[v] for k,v in (("head","head"),("kind","kind"),("version","new"))):
                        raise ValueError("Cerință sau commit schimbat")
                    g=gradle_draft(p["repository"],current["path"],c["kind"],current["old"],c["version"],c["head"])
                    base=Developer(p["repository"]).call("GET","")["default_branch"]
                    proposal={"state":"batch_draft_unverified","repository":p["repository"],"base":base,"head":g["head"],"changes":[{"path":g["path"],"content":g["content"]}],"gradle_spec":{k:g[k] for k in ("blob_sha","kind","old","new")},"policy_verified":False,"release_authorized":False}
                else:
                    proposal=draft(store,p["incident"],p["package"],discovery)
                if proposal["repository"]!=p["repository"]:
                    raise ValueError("Repository schimbat")
                job=store.enqueue("Internal remediation "+key)
                with store.db:
                    store.db.execute("UPDATE jobs SET state='running' WHERE id=? AND state='queued'",(job,))
                store.finish(job,proposal)
                p["pipeline"]=job
                save(store,key,p,"launching")
                launch(store,job,p["workflow"])
                if "gradle_confirmation" not in p:
                    enable(store,job)
                save(store,key,p,"waiting_ci",60)
            elif state=="waiting_ci":
                result=inspect(store,p["pipeline"])
                if result.get("manual_reconciliation") or result["state"] in ("reconciliation_required","manual_reconciliation"):
                    raise ValueError("Pipeline necesită reconciliere")
                if result["state"]=="ci_passed":
                    data=inventory(store,p["pipeline"])
                    matches=[a for a in data["artifacts"] if a["name"]==p["artifact_name"] and not a["expired"]]
                    if len(matches)!=1 or data["partial"]:
                        raise ValueError("Artefact ambiguu sau absent")
                    save(store,key,p,"downloading")
                    p["artifact"]=download(store,p["pipeline"],matches[0]["id"])
                    save(store,key,p,"artifact_ready")
                elif result["state"] in ("waiting_ci","ci_failed"):
                    if result["state"]=="ci_failed":
                        retry=store.db.execute("SELECT state FROM retry_control WHERE id=?",(p["pipeline"],)).fetchone()
                        if not retry or retry[0]!="enabled":
                            raise ValueError("Autocorecție oprită")
                    save(store,key,p,"waiting_ci",120)
                else:
                    raise ValueError("Stare pipeline neașteptată")
            elif state=="artifact_ready":
                save(store,key,p,"validating")
                p["validation"]=validate(store,p["package"],p["artifact"]["filename"])
                if (p["validation"].get("state")!="temporary_edit_validated" or p["validation"].get("signature_verified") is not True or p["validation"].get("pipeline")!=p["pipeline"] or p["validation"].get("sha256")!=p["artifact"]["sha256"] or not p["validation"].get("version_code")):
                    raise ValueError("Dovezi de validare incomplete")
                save(store,key,p,"validated")
                events.append({"id":key,"state":"validated","publication_authorized":False,"validation":p["validation"]})
        except AIUnavailable:
            p["ai_attempts"]=p.get("ai_attempts",0)+1
            if state=="queued" and p["ai_attempts"]<8:
                save(store,key,p,"queued",min(21600,900*2**(p["ai_attempts"]-1)))
            else:
                save(store,key,p,"reconciliation_required")
                events.append({"id":key,"state":"reconciliation_required","error":"AIUnavailable"})
        except Exception as exc:
            p["error"]=type(exc).__name__
            save(store,key,p,"reconciliation_required")
            events.append({"id":key,"state":"reconciliation_required","error":p["error"]})
    return events

def status(store,key):
    init(store)
    row=store.db.execute("SELECT * FROM remediation_flows WHERE id=?",(key,)).fetchone()
    if not row:
        raise ValueError("Flux absent")
    return {"id":key,"state":row["state"],**json.loads(row["payload"]),"publication_authorized":False}
