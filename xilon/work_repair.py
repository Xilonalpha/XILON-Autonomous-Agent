import os
from xilon.account_guard import records
from xilon.remediation_queue import launch_portfolio

def launch(store,incident,package,project):
    if os.getenv("XILON_WORK_REPAIR")!="1":
        raise ValueError("Remedierea Work dezactivată")
    matches=[r for r in records(store) if r["id"]==incident and r.get("packages")==[package] and not r.get("evidence_partial",True) and r.get("assessment",{}).get("scope")=="application"]
    if len(matches)!=1:
        raise ValueError("Incident absent, ambiguu sau incomplet")
    project(package)
    return launch_portfolio(store,project,{incident},package_filter=package)
