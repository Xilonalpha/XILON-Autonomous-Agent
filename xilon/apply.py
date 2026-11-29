import base64
import json
import re
from xilon.developer import Developer

def apply_draft(store, job_id):
    if not re.fullmatch(r"[a-f0-9]{32}", job_id):
        raise ValueError("ID invalid")
    row = store.db.execute("SELECT result FROM jobs WHERE id=? AND state='done'", (job_id,)).fetchone()
    if not row:
        raise ValueError("Propunere inexistentă")
    draft = json.loads(row[0])
    if not isinstance(draft, dict) or draft.get("state") != "draft_unverified":
        raise ValueError("Nu este o propunere de corecție")
    path = draft["path"]
    # Do not permit generated edits to CI, scripts, dependency manifests or secrets.
    if not re.fullmatch(r"(?:app/src/|src/)[A-Za-z0-9_./-]+\.(?:kt|java)", path):
        raise ValueError("Doar surse Kotlin/Java autorizate")
    dev = Developer(draft["repository"])
    repo = dev.call("GET", "")
    base = repo["default_branch"]
    from urllib.parse import quote
    head = dev.call("GET", "/git/ref/heads/" + quote(base, safe="/"))["object"]["sha"]
    current = dev.read(path, head)
    if current["sha"] != draft["base_sha"]:
        raise ValueError("Sursa s-a modificat; regenerează propunerea")
    content = draft["proposal"]["proposed_content"]
    if not isinstance(content, str) or not content.strip() or len(content)>150000 or content == current["content"]:
        raise ValueError("Conținut invalid sau identic")
    branch = "xilon/repair-" + job_id
    dev.call("POST", "/git/refs", json={"ref":"refs/heads/"+branch,"sha":head})
    commit = dev.call("PUT", "/contents/" + quote(path,safe="/"), json={"message":"XILON: proposed repair "+job_id,"content":base64.b64encode(content.encode()).decode(),"sha":current["sha"],"branch":branch})
    pr = dev.call("POST", "/pulls", json={"title":"XILON repair "+job_id,"head":branch,"base":base,"draft":True,"body":"Generated repair; requires human review and CI. No tests claimed."})
    return {"state":"draft_pr_created","branch":branch,"commit":commit["commit"]["sha"],"pr":pr["html_url"],"number":pr["number"]}

def pull_status(repository, number):
    if not isinstance(number,int) or isinstance(number,bool) or number<=0:
        raise ValueError("PR invalid")
    dev=Developer(repository)
    pr=dev.call("GET",f"/pulls/{number}")
    checks=dev.call("GET","/commits/"+pr["head"]["sha"]+"/check-runs",params={"per_page":100})
    return {"state":pr["state"],"draft":pr.get("draft"),"merged":pr.get("merged"),"checks":[{"name":c["name"],"status":c["status"],"conclusion":c.get("conclusion")} for c in checks["check_runs"]],"more":checks.get("total_count",0)>100}
