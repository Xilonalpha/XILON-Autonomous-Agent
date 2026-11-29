"""Build an evidence-based remediation queue; explicit start per candidate."""
import os
import json
from xilon.account_guard import records, remediation_plan
from xilon.remediation_flow import start

SUPPORTED={"subscription_currency","subscription_general","missing_sources","privacy"}

def candidates(store,project):
    config=json.loads(os.getenv("XILON_REMEDIATION_TARGETS","{}"))
    allowed=set(os.getenv("XILON_WORKFLOWS","").split(","))
    items=[]
    for record in records(store)[:50]:
        plan=remediation_plan(store,record["id"])
        for package in plan["packages"]:
            item={"incident":record["id"],"package":package,"state":"blocked"}
            try:
                repo=project(package)
                target=config.get(package,{})
                workflow=target.get("workflow")
                artifact=target.get("artifact")
                item.update(repository=repo,workflow=workflow,artifact=artifact)
                if not plan["tasks"] or any(t["category"] not in SUPPORTED or t["destination"]=="account_console" for t in plan["tasks"]):
                    item["reason"]="manual_policy_review"
                elif not isinstance(workflow,str) or repo+":"+workflow not in allowed or not isinstance(artifact,str) or not artifact or len(artifact)>200:
                    item["reason"]="target_not_configured"
                else:
                    item["state"]="ready_for_owner_start"
            except Exception as exc:
                item["reason"]=type(exc).__name__
            items.append(item)
    return {"candidates":items,"publication_authorized":False,"scope":"latest_50_incidents"}

def launch_candidate(store,incident,package,project):
    matches=[item for item in candidates(store,project)["candidates"] if item["incident"]==incident and item["package"]==package and item["state"]=="ready_for_owner_start"]
    if len(matches)!=1:
        raise ValueError("Candidat absent, ambiguu sau blocat")
    item=matches[0]
    return start(store,incident,package,item["workflow"],item["artifact"],project)
