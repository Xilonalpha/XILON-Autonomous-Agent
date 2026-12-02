"""Build an evidence-based remediation queue; explicit start per candidate."""
import os
import json
from xilon.account_guard import records, remediation_plan
from xilon.remediation_flow import start

SUPPORTED={"subscription_currency","subscription_general","missing_sources","privacy","listing_mismatch"}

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
                if record.get("evidence_partial",True) or record.get("assessment",{}).get("scope")!="application" or record.get("packages")!=[package]:
                    item["reason"]="incident_evidence_incomplete_or_ambiguous"
                elif not plan["tasks"] or any(t["category"] not in SUPPORTED or t["destination"]=="account_console" for t in plan["tasks"]):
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


def launch_portfolio(store, project, incident_ids, package_filter=None):
    """Queue explicitly requested, configured repairs once per incident/package."""
    allowed_ids=set(incident_ids)
    start_results=[]
    for item in candidates(store,project)["candidates"]:
        if item["incident"] not in allowed_ids or (package_filter is not None and item["package"]!=package_filter):
            continue
        result={"incident":item["incident"],"package":item["package"]}
        if item["state"]!="ready_for_owner_start":
            start_results.append({**result,"state":"blocked","reason":item.get("reason")})
            continue
        try:
            init_history(store)
            existing=store.db.execute("SELECT state FROM portfolio_repair_requests WHERE incident=? AND package=?",(item["incident"],item["package"])).fetchone()
            if existing:
                start_results.append({**result,"state":"already_requested","previous":existing[0]})
                continue
            with store.db:
                claimed=store.db.execute("INSERT OR IGNORE INTO portfolio_repair_requests VALUES(?,?,'starting')",(item["incident"],item["package"])).rowcount
            if claimed!=1:
                start_results.append({**result,"state":"already_requested"})
                continue
            flow=launch_candidate(store,item["incident"],item["package"],project)
            with store.db:
                store.db.execute("UPDATE portfolio_repair_requests SET state=? WHERE incident=? AND package=?",(flow["id"],item["incident"],item["package"]))
            start_results.append({**result,**flow})
        except Exception as exc:
            start_results.append({**result,"state":"requires_reconciliation","error":type(exc).__name__})
    return {"results":start_results,"publication_authorized":False}

def init_history(store):
    store.db.execute("CREATE TABLE IF NOT EXISTS portfolio_repair_requests (incident TEXT, package TEXT, state TEXT NOT NULL, PRIMARY KEY(incident,package))")
    store.db.commit()


def correlate_rejections(store, project):
    """Correlate explicit version-code leads; do not infer review decisions."""
    from xilon.publisher import init as init_publications
    init_publications(store)
    plans=[(row["id"],json.loads(row["payload"])) for row in store.db.execute(
        "SELECT id,payload FROM publication_plans WHERE state='draft_submitted'")]
    result=[]
    for record in records(store)[:50]:
        assessment=record.get("assessment",{})
        if record.get("evidence_partial",True) or assessment.get("scope")!="application":
            continue
        versions=assessment.get("version_codes",[])
        if len(versions)!=1 or len(record.get("packages",[]))!=1:
            continue
        package=record["packages"][0]
        try:
            project(package)
        except Exception:
            continue
        matches=[key for key,p in plans if p["package"]==package and str(p.get("version_code"))==str(versions[0])]
        if len(matches)==1:
            result.append({"incident":record["id"],"package":package,"publication":matches[0],
                           "version_code":versions[0],"state":"correlated_notice_lead",
                           "review_verified":False})
    return {"correlations":result,"publication_authorized":False}

def retry_correlated(store, project, incident, package):
    """Owner-requested retry, limited to three portfolio requests per package in total."""
    matches=[x for x in correlate_rejections(store,project)["correlations"]
             if x["incident"]==incident and x["package"]==package]
    if len(matches)!=1:
        raise ValueError("Corelare absentă sau ambiguă")
    init_history(store)
    publication=matches[0]["publication"]
    store.db.execute("CREATE TABLE IF NOT EXISTS rejection_retry_claims (publication TEXT PRIMARY KEY, incident TEXT NOT NULL, package TEXT NOT NULL)")
    store.db.commit()
    count=store.db.execute("SELECT COUNT(*) FROM portfolio_repair_requests WHERE package=?",(package,)).fetchone()[0]
    if count>=3:
        raise ValueError("Limită de remedieri atinsă; necesită verificare")
    eligible=[x for x in candidates(store,project)["candidates"] if x["incident"]==incident and x["package"]==package and x["state"]=="ready_for_owner_start"]
    if len(eligible)!=1:
        raise ValueError("Remediere neeligibilă")
    with store.db:
        store.db.execute("BEGIN IMMEDIATE")
        reserved=store.db.execute("SELECT COUNT(*) FROM rejection_retry_claims WHERE package=?",(package,)).fetchone()[0]
        if reserved>=3:
            raise ValueError("Limită rezervări remedieri atinsă")
        if store.db.execute("INSERT OR IGNORE INTO rejection_retry_claims VALUES(?,?,?)",(publication,incident,package)).rowcount!=1:
            raise ValueError("Versiunea are deja o încercare rezervată; verifică istoricul")
    return launch_portfolio(store,project,{incident},package_filter=package)


def auto_retry_new(store, project, new_incidents):
    """Opt-in repair of newly detected, version-correlated policy leads only."""
    if os.getenv("XILON_AUTO_REJECTION_RETRY","0")!="1":
        return []
    allowed=set(os.getenv("XILON_AUTO_REJECTION_PACKAGES","").split(","))
    fresh={r["id"] for r in new_incidents if not r.get("evidence_partial",True)}
    if not fresh:
        return []
    events=[]
    for item in correlate_rejections(store,project)["correlations"]:
        if item["incident"] not in fresh or item["package"] not in allowed:
            continue
        try:
            result=retry_correlated(store,project,item["incident"],item["package"])
            events.append({**item,"retry":result})
        except Exception as exc:
            events.append({**item,"retry_error":type(exc).__name__})
    return events
