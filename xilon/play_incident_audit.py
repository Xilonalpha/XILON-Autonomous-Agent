"""Coordinate evidence collection for a recorded Play incident, without writes."""
from xilon.account_guard import remediation_plan
from xilon.billing_source_audit import audit as billing
from xilon.privacy_audit import audit as privacy
from xilon.store_evidence import audit as store_audit
from xilon.sdk_audit import audit as sdk

def collect(store,incident,package,discovery):
    plan=remediation_plan(store,incident)
    if package not in plan["packages"]:
        raise ValueError("Pachet neasociat incidentului")
    source=discovery(store,incident,package)
    repo,head=source["repository"],source["head"]
    categories={t["category"] for t in plan["tasks"]}
    jobs={}
    if categories & {"subscription_currency","subscription_general"}:
        jobs["billing"]=lambda:billing(repo)
    if categories & {"privacy","privacy_link"}:
        jobs["privacy"]=lambda:privacy(repo)
    if "listing_mismatch" in categories:
        jobs["identity"]=lambda:store_audit(repo,package,"identity")
    if "missing_sources" in categories:
        jobs["sources"]=lambda:store_audit(repo,package,"sources")
    if "sdk" in categories:
        jobs["sdk"]=lambda:sdk(repo)
    reports={}
    for name,run in jobs.items():
        try:
            result=run()
            if result.get("head")!=head:
                reports[name]={"state":"snapshot_changed"}
            else:
                reports[name]={"state":"partial" if result.get("partial") else "collected","evidence":result}
        except Exception as exc:
            reports[name]={"state":"failed","error":type(exc).__name__}
    unsupported=sorted(categories-{"subscription_currency","subscription_general","privacy","privacy_link","listing_mismatch","missing_sources"})
    return {"incident":incident,"package":package,"repository":repo,"head":head,"source_candidates":source["candidates"],"audits":reports,"manual_categories":unsupported,"partial":bool(source.get("partial")) or bool(unsupported) or not reports or any(x["state"]!="collected" for x in reports.values()),"policy_verified":False,"publication_authorized":False,"repository_writes":False}
