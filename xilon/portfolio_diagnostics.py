"""Read-only coordinated project diagnostics with bounded external calls."""
from xilon.context import projects
from xilon.integrations import github_status, github_failed_jobs

def audit():
    result=[]
    configured=projects()
    for repo in configured[:10]:
        item={"repository":repo}
        for name,fn in (("status",github_status),("failures",github_failed_jobs)):
            try:
                item[name]=fn(repo)
            except Exception as exc:
                item[name]={"error":type(exc).__name__}
        result.append(item)
    return {"projects":result,"configured_count":len(configured),"partial":len(configured)>10 or any("error" in item[k] for item in result for k in ("status","failures") if isinstance(item[k],dict)),"writes_performed":False}
