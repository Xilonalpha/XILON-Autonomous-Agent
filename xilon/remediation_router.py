from xilon.account_guard import records, remediation_plan
from xilon.remediation_queue import SUPPORTED, launch_candidate, candidates
from xilon.gradle_repair import notice_plan
import os
import json

def diagnose(store,incident,package,project):
    record=next((r for r in records(store) if r["id"]==incident),None)
    if not record or record.get("evidence_partial",True) or record.get("packages")!=[package] or record.get("assessment",{}).get("scope")!="application":
        raise ValueError("Incident incomplet sau ambiguu")
    plan=remediation_plan(store,incident)
    categories={t["category"] for t in plan["tasks"]}
    base={"incident":incident,"package":package,"categories":sorted(categories),"console_verified":False,"release_authorized":False}
    if categories=={"sdk"}:
        proposal=notice_plan(store,incident,package,project)
        return {**base,"executor":"gradle","state":"confirmation_required","proposal":proposal}
    if categories and categories<=SUPPORTED:
        matches=[x for x in candidates(store,project)["candidates"] if x["incident"]==incident and x["package"]==package]
        if len(matches)==1:
            return {**base,"executor":"policy","state":matches[0]["state"],"target":matches[0]}
    return {**base,"executor":None,"state":"manual_review_required"}

def launch(store,incident,package,project,confirmation=None):
    decision=diagnose(store,incident,package,project)
    if decision["executor"]=="policy" and decision["state"]=="ready_for_owner_start":
        return launch_candidate(store,incident,package,project)
    if decision["executor"]=="gradle":
        if not isinstance(confirmation,dict):
            return decision
        p=decision["proposal"]
        if confirmation.get("head")!=p["head"] or confirmation.get("kind")!=p["kind"] or confirmation.get("version")!=p["new"]:
            raise ValueError("Confirmare expirată sau diferită")
        from xilon.remediation_flow import start
        target=json.loads(os.getenv("XILON_REMEDIATION_TARGETS","{}")).get(package,{})
        if confirmation.get("workflow")!=target.get("workflow") or not target.get("artifact"):
            raise ValueError("Țintă CI/AAB neconfigurată sau diferită")
        return start(store,incident,package,target["workflow"],target["artifact"],project,gradle_confirmation=confirmation)
    return decision
