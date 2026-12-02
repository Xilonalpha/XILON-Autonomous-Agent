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

ACCOUNT_TOOLS={"release_dashboard":"Inspect persisted release observations and monitoring errors",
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
