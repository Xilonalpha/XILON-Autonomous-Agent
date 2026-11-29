import os
import re
from urllib.parse import quote
from xilon.developer import Developer

def dispatch(repository, workflow, branch):
    if not isinstance(workflow,str) or not re.fullmatch(r"[A-Za-z0-9_.-]+\.ya?ml",workflow):
        raise ValueError("Workflow invalid")
    if repository + ":" + workflow not in os.environ.get("XILON_WORKFLOWS","").split(","):
        raise ValueError("Workflow neautorizat")
    if not re.fullmatch(r"xilon/repair-[a-f0-9]{32}",branch):
        raise ValueError("Ramură neautorizată")
    dev=Developer(repository)
    head=dev.call("GET","/git/ref/heads/"+quote(branch,safe="/"))["object"]["sha"]
    response=__import__("requests").post(dev.base+"/actions/workflows/"+quote(workflow,safe="")+"/dispatches",headers=dev.headers,json={"ref":branch},timeout=30)
    response.raise_for_status()
    return {"state":"dispatch_accepted","branch":branch,"head_sha":head,"workflow":workflow}

def runs(repository, branch):
    if not re.fullmatch(r"xilon/repair-[a-f0-9]{32}",branch):
        raise ValueError("Ramură neautorizată")
    dev=Developer(repository)
    data=dev.call("GET","/actions/runs",params={"branch":branch,"per_page":30})
    return {"runs":[{k:r.get(k) for k in ("id","head_sha","status","conclusion","html_url","name")} for r in data["workflow_runs"]],"more":data.get("total_count",0)>30}
