"""Prioritize recorded Play incidents without claiming live Console verification."""
from xilon.account_guard import records, remediation_plan
from xilon.remediation_queue import candidates

def report(store,project):
    queue=candidates(store,project)["candidates"]
    lookup={(x["incident"],x["package"]):x for x in queue}
    items=[]
    for record in records(store)[:50]:
        assessment=record["assessment"]
        plan=remediation_plan(store,record["id"])
        packages=plan["packages"] or [None]
        for package in packages:
            target=lookup.get((record["id"],package),{})
            account=assessment.get("scope")=="account"
            items.append({"incident":record["id"],"package":package,
                "priority":"account_first" if account else "application_review",
                "categories":[t["category"] for t in plan["tasks"]],
                "checks":[c for t in plan["tasks"] for c in t["checks"]],
                "version_codes":assessment.get("version_codes",[]),
                "deadline_candidates":assessment.get("deadline_candidates",[]),
                "state":"owner_console_review" if account else target.get("state","blocked"),
                "blocker":target.get("reason"),
                "repository":target.get("repository"),
                "console_verified":False})
    items.sort(key=lambda x:x["priority"]!="account_first")
    return {"play_priorities":items,"scope":"latest_50_recorded_notices","console_verified":False,"publication_authorized":False}
