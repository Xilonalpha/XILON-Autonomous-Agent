"""Explicit tool registry; model output never becomes a shell command."""
from xilon.work_terminal import execute
from xilon.work_desktop import status

TOOLS={"desktop_status":"Inspect graphical runtime availability",
       "system":"Inspect operating system and architecture",
       "disk":"Inspect workspace filesystem capacity",
       "git_version":"Inspect installed Git version",
       "python_version":"Inspect installed Python version",
       "list":"List private workspace entries"}

def dispatch(name):
    if not isinstance(name,str) or name not in TOOLS:
        raise ValueError("Instrument neautorizat")
    if name=="desktop_status":
        return status()
    return execute(name)

ACCOUNT_TOOLS={"release_readiness":"Check exact validated remediation artifact and draft readiness",
               "campaign_adapt":"Propose two unverified promotional variants based on observed trends",
               "campaign_analysis":"Analyze observed campaign trends without attribution claims",
               "campaign_prepare":"Generate and schedule a local campaign proposal pending owner approval",
               "marketing_draft":"Draft promotional copy from existing listing; never publish",
               "campaign_status":"Inspect campaign status by id",
               "repair_prepare":"Prepare a local repair proposal for owner approval; never launch",
               "repair_diagnose":"Diagnose exact incident and package before owner-authorized repair",
               "repair_status":"Inspect a persistent remediation flow by id",
               "release_dashboard":"Inspect persisted release observations and monitoring errors",
               "recovery_status":"Inspect interrupted operations requiring reconciliation",
               "repair_candidates":"Inspect configured remediation candidates and blockers",
               "play_incidents":"List stored policy incident categories and packages",
               "play_scan":"Refresh policy leads from Gmail without changing Google Play",
               "repository_check":"Check authorized repository for a package"}

def account_dispatch(name,args,store,project,scan,list_incidents):
    import os
    if os.getenv("XILON_WORK_ACCOUNT_TOOLS")!="1" or store is None:
        raise ValueError("Instrumente cont dezactivate")
    if not isinstance(args,dict):
        raise ValueError("Argumente invalide")
    if name=="campaign_prepare":
        if set(args)!={"package","language","platform","when"} or any(not isinstance(v,str) or not v or len(v)>200 for v in args.values()):
            raise ValueError("Argumente campanie invalide")
        from xilon.work_campaign import prepare
        return prepare(store,args["package"],args["language"],args["platform"],args["when"],project)
    if name=="marketing_draft":
        if set(args)!={"package","language","platform"} or any(not isinstance(v,str) or not v or len(v)>200 for v in args.values()):
            raise ValueError("Argumente marketing invalide")
        from xilon.work_marketing import draft
        return draft(args["package"],args["language"],args["platform"],project)
    if name=="campaign_adapt":
        if set(args)!={"id","language"} or any(not isinstance(v,str) or not v or len(v)>200 for v in args.values()) or len(args["id"])!=32:
            raise ValueError("Argumente invalide")
        from xilon.work_marketing_adaptive import propose
        return propose(store,args["id"],args["language"],project)
    if name=="campaign_analysis":
        if set(args)!={"id"} or not isinstance(args["id"],str) or len(args["id"])!=32:
            raise ValueError("Identificator invalid")
        from xilon.work_marketing_analysis import analyze
        return analyze(store,args["id"])
    if name=="campaign_status":
        if set(args)!={"id"} or not isinstance(args["id"],str) or len(args["id"])!=32:
            raise ValueError("Identificator invalid")
        from xilon.work_campaign import status
        result=status(store,args["id"])
        project(result["package"])
        return {k:result[k] for k in ("id","state","package","platform","published","scheduled_at") if k in result}
    if name in ("repair_diagnose","repair_prepare"):
        if set(args)!={"incident","package"} or any(not isinstance(v,str) or not v or len(v)>200 for v in args.values()):
            raise ValueError("Incident sau pachet invalid")
        if name=="repair_prepare":
            from xilon.work_repair import prepare
            return prepare(store,args["incident"],args["package"],project)
        from xilon.remediation_router import diagnose
        return diagnose(store,args["incident"],args["package"],project)
    if name=="release_readiness":
        if set(args)!={"id"} or not isinstance(args["id"],str) or len(args["id"])!=32:
            raise ValueError("Identificator invalid")
        from xilon.work_release_readiness import inspect
        return inspect(store,args["id"],project)
    if name=="repair_status":
        if set(args)!={"id"} or not isinstance(args["id"],str) or len(args["id"])!=32:
            raise ValueError("Identificator invalid")
        from xilon.remediation_flow import status
        result=status(store,args["id"])
        project(result["package"])
        return {k:result[k] for k in ("id","state","package","incident","publication_authorized") if k in result}
    if name in ("release_dashboard","recovery_status"):
        if args:
            raise ValueError("Argumente neașteptate")
        if name=="release_dashboard":
            from xilon.review_monitor import dashboard
            return dashboard(store)
        from xilon.recovery import report
        return report(store)
    if name=="repair_candidates":
        if args:
            raise ValueError("Argumente neașteptate")
        from xilon.remediation_queue import candidates
        return candidates(store,project)
    if name in ("play_incidents","play_scan"):
        if args:
            raise ValueError("Argumente neașteptate")
        report=scan(store) if name=="play_scan" else list_incidents(store)
        rows=report.get("new_incidents",report.get("incidents",[]))
        return {"incidents":[{"id":r["id"],"packages":r.get("packages",[]),
                 "scope":r.get("assessment",{}).get("scope"),
                 "evidence_partial":r.get("evidence_partial",True)} for r in rows[:30]],
                 "verified":False,"more":report.get("more")}
    if name=="repository_check":
        if set(args)!={"package"} or not isinstance(args["package"],str):
            raise ValueError("Pachet invalid")
        from xilon.developer import Developer
        repo=project(args["package"])
        dev=Developer(repo)
        data=dev.call("GET","")
        return {"repository":repo,"default_branch":data.get("default_branch")}
    raise ValueError("Instrument necunoscut")
