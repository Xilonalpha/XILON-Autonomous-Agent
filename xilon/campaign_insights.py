"""Compare actual observations for the same publication, without cross-platform ranking."""
from xilon.commercial import history

def analyze(store,key):
    groups={}
    for item in history(store,key)["observations"]:
        if item.get("visibility")!="public":
            continue
        groups.setdefault((item["platform"],item["remote_id"]),[]).append(item)
    changes=[]
    for (platform,identifier),items in groups.items():
        if len(items)<2:
            continue
        latest,previous=items[0],items[1]
        if latest["observed"]<=previous["observed"]:
            continue
        delta={k:v-previous["metrics"][k] for k,v in latest["metrics"].items() if k in previous["metrics"] and type(v) is int and type(previous["metrics"][k]) is int}
        changes.append({"platform":platform,"remote_id":identifier,"seconds":latest["observed"]-previous["observed"],"delta":delta})
    return {"campaign":key,"changes":changes,"recommendation":"Collect additional comparable observations before changing campaign strategy" if not changes else "Review changes within each publication; test one content variable at a time","causality_verified":False,"automatic_publication":False,"automatic_spending":False}
