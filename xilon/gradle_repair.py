"""Deterministic, review-only Gradle version changes. Never executes build scripts."""
import re
from xilon.developer import Developer
from urllib.parse import quote

def replace_version(path,content,kind,old,new):
    if not re.fullmatch(r"(?:app/)?build\.gradle(?:\.kts)?",path):
        raise ValueError("Fișier Gradle neautorizat")
    if kind in ("targetSdk","compileSdk"):
        if not all(re.fullmatch(r"[1-9][0-9]{0,2}",str(v)) for v in (old,new)) or int(new)<=int(old):
            raise ValueError("Versiune SDK invalidă")
        pattern=rf"^(\s*{kind}(?:Version)?\s*(?:=\s*|\(\s*|\s+)){re.escape(str(old))}(\s*\)?\s*;?\s*)$"
    elif kind=="billing":
        if not all(re.fullmatch(r"\d+\.\d+\.\d+",str(v)) for v in (old,new)) or tuple(map(int,new.split(".")))<=tuple(map(int,old.split("."))):
            raise ValueError("Versiune Billing invalidă")
        pattern=rf"""^(\s*implementation\s*\(?\s*["']com\.android\.billingclient:billing(?:-ktx)?:){re.escape(old)}(["']\s*\)?\s*;?\s*)$"""
    else:
        raise ValueError("Tip neacceptat")
    if "/*" in content or '"""' in content or "'''" in content:
        raise ValueError("Context Gradle ambiguu; revizuire manuală")
    lines=content.splitlines(keepends=True)
    matches=[]
    for i,line in enumerate(lines):
        match=re.fullmatch(pattern,line.rstrip("\r\n"))
        if match:
            matches.append((i,match))
    if len(matches)!=1:
        raise ValueError("Declarație absentă sau ambiguă")
    i,match=matches[0]
    ending=lines[i][len(lines[i].rstrip("\r\n")):]
    lines[i]=match[1]+str(new)+match[2]+ending
    return "".join(lines)

def draft(repository,path,kind,old,new,expected_head):
    dev=Developer(repository)
    branch=dev.call("GET","")["default_branch"]
    head=dev.call("GET","/git/ref/heads/"+quote(branch,safe="/"))["object"]["sha"]
    if head!=expected_head:
        raise ValueError("Commit modificat")
    source=dev.read(path,head)
    updated=replace_version(path,source["content"],kind,old,new)
    return {"state":"gradle_review_required","repository":repository,"head":head,"path":path,"blob_sha":source["sha"],"kind":kind,"old":old,"new":new,"content":updated,"policy_verified":False,"ci_verified":False,"repository_writes":False}


def launch_repair(store, repository, path, kind, old, new, expected_head, workflow):
    """Owner-triggered deterministic repair using the existing CI pipeline."""
    import os
    from xilon.pipeline import launch
    if repository+":"+workflow not in os.getenv("XILON_WORKFLOWS","").split(","):
        raise ValueError("Workflow neautorizat")
    proposal = draft(repository,path,kind,old,new,expected_head)
    dev = Developer(repository)
    base = dev.call("GET","")["default_branch"]
    if dev.call("GET","/git/ref/heads/"+quote(base,safe="/"))["object"]["sha"] != expected_head:
        raise ValueError("Commit modificat")
    batch = {"state":"batch_draft_unverified","repository":repository,"base":base,
             "head":expected_head,"changes":[{"path":path,"content":proposal["content"]}],
             "gradle_spec":{k:proposal[k] for k in ("blob_sha","kind","old","new")},
             "policy_verified":False,"release_authorized":False}
    key=store.enqueue("Internal deterministic Gradle repair")
    with store.db:
        store.db.execute("UPDATE jobs SET state='running' WHERE id=? AND state='queued'",(key,))
    store.finish(key,batch)
    return launch(store,key,workflow)


def discover_repair(repository, kind, required_version):
    """Select a unique literal declaration; required version must be supplied by owner."""
    from xilon.sdk_audit import audit
    if kind not in ("targetSdk","compileSdk","billing"):
        raise ValueError("Tip neacceptat")
    required_version=str(required_version)
    pattern=r"[1-9][0-9]{0,2}" if kind!="billing" else r"[0-9]+\.[0-9]+\.[0-9]+"
    if not re.fullmatch(pattern,required_version):
        raise ValueError("Versiune cerută invalidă")
    report=audit(repository)
    if report["partial"]:
        raise ValueError("Audit incomplet; nu se aplică modificări")
    candidates=[]
    for item in report["findings"]:
        for finding in item["findings"]:
            if finding["kind"] in (kind,kind+"Version"):
                candidates.append((item["path"],str(finding["value"])))
    if len(candidates)!=1:
        raise ValueError("Declarație absentă sau ambiguă; verificare manuală")
    path,old=candidates[0]
    proposal=draft(repository,path,kind,old,required_version,report["head"])
    return {**proposal,"required_version_source":"owner_supplied","policy_verified":False}


def launch_discovered(store, repository, kind, required_version, workflow):
    proposal=discover_repair(repository,kind,required_version)
    return launch_repair(store,repository,proposal["path"],kind,proposal["old"],
                         proposal["new"],proposal["head"],workflow)


def incident_repair(store, incident_id, package, project, kind, required_version, workflow=None):
    """Bind SDK repair to a recorded incident and an authorized package."""
    from xilon.account_guard import remediation_plan
    plan=remediation_plan(store,incident_id)
    if package not in plan["packages"]:
        raise ValueError("Pachet neasociat incidentului")
    categories={task["category"] for task in plan["tasks"]}
    if categories != {"sdk"}:
        raise ValueError("Incidentul nu este exclusiv SDK; necesită analiză separată")
    repository=project(package)
    if workflow is None:
        proposal=discover_repair(repository,kind,required_version)
        return {**{k:v for k,v in proposal.items() if k!="content"},
                "incident_id":incident_id,"package":package,
                "console_verified":False,"release_authorized":False}
    result=launch_discovered(store,repository,kind,required_version,workflow)
    return {**result,"incident_id":incident_id,"package":package,
            "console_verified":False,"release_authorized":False}


def notice_plan(store, incident_id, package, project):
    """Read-only discovery from a unique explicit requirement in a recorded notice."""
    from xilon.account_guard import records
    record=next((r for r in records(store) if r["id"]==incident_id),None)
    if not record or package not in record["packages"]:
        raise ValueError("Incident sau pachet neasociat")
    if record.get("evidence_partial",True):
        raise ValueError("Notificare incompletă")
    assessment=record["assessment"]
    if assessment.get("scope")!="application":
        raise ValueError("Incidentul nu este specific aplicației")
    candidates=assessment.get("sdk_requirement_candidates",[])
    if len(candidates)!=1:
        raise ValueError("Cerință absentă sau ambiguă; verifică documentația Google")
    candidate=candidates[0]
    proposal=discover_repair(project(package),candidate["kind"],candidate["version"])
    return {**{k:v for k,v in proposal.items() if k!="content"},
            "incident_id":incident_id,"package":package,
            "required_version_source":"unverified_notice","console_verified":False,
            "policy_verified":False,"release_authorized":False}


def confirm_notice_repair(store, incident_id, package, project, kind, version, workflow):
    """Owner confirms the exact extracted requirement; stale or ambiguous evidence fails closed."""
    proposal=notice_plan(store,incident_id,package,project)
    if proposal["kind"]!=kind or proposal["new"]!=version:
        raise ValueError("Confirmarea nu corespunde cerinței extrase")
    result=launch_repair(store,proposal["repository"],proposal["path"],kind,
                         proposal["old"],version,proposal["head"],workflow)
    return {**result,"incident_id":incident_id,"package":package,
            "required_version_source":"owner_confirmed_notice",
            "policy_verified":False,"release_authorized":False}
