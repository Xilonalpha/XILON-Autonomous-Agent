from xilon.marketing import get
from xilon.social import status

def summary(store,key):
    campaign=get(store,key)
    posts=status(store,key)["posts"]
    return {"campaign":key,"planned_platforms":len(campaign["posts"]),
            "confirmed_publications":sum(p["state"]=="published" for p in posts),
            "ambiguous_attempts":sum(p["state"]=="reconciliation_required" for p in posts),
            "reach":None,"clicks":None,"installs":None,"revenue":None,
            "external_analytics_connected":False}
