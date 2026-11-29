import os
import json
from xilon.play import package_allowed
from xilon.context import projects
from xilon.release import inspect_tracks, inspect_listings
from xilon.billing_audit import audit
from xilon.account_guard import account_report

def inspect_portfolio(store):
    mapping=json.loads(os.getenv("XILON_PACKAGE_REPOSITORIES","{}"))
    results=[]
    for package in sorted(set(p.strip() for p in os.getenv("XILON_PACKAGES","").split(",") if p.strip()))[:30]:
        package_allowed(package)
        repository=mapping.get(package)
        item={"package":package,"repository":repository if repository in projects() else None}
        for name,fn in (("tracks",inspect_tracks),("listings",inspect_listings),("billing",audit)):
            try:
                value=fn(package)
                if name=="billing":
                    item[name]={"product_count":len(value["products"]),"partial":value["partial"]}
                elif name=="listings":
                    item[name]={"languages":[x.get("language") for x in value["listings"]]}
                else:
                    item[name]=value
            except Exception as exc:
                item[name]={"error":type(exc).__name__}
        results.append(item)
    return {"applications":results,"account":account_report(store),"scope":"configured packages only",
            "review_status_verified":False}
