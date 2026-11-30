"""Rank verified source evidence for policy repair without treating signals as violations."""
from xilon.batch_repair import permitted

def rank(report):
    scores={}
    details={}
    for name,entry in report["audits"].items():
        if entry["state"] not in ("collected","partial"):
            continue
        evidence=entry["evidence"]
        for item in evidence.get("billing_findings",evidence.get("findings",[])):
            path=item.get("path")
            if not permitted(path,True) or not item.get("blob_sha"):
                continue
            signals=item.get("findings",[])
            labels=[s["signal"] for s in signals]
            labels+=item.get("signals",[])
            if name=="identity" and (item.get("identity") or item.get("labels") or item.get("launcher_overrides")):
                labels.append("installed_identity")
            if item.get("attribution_lines"):
                labels.append("attribution")
            if item.get("url_hosts"):
                labels.append("external_hosts")
            if not labels:
                continue
            score=len(set(labels))+ (5 if "literal_price" in labels else 0)
            scores[path]=scores.get(path,0)+score
            details.setdefault(path,set()).update(name+":"+label for label in labels)
    for item in report["source_candidates"]:
        path=item.get("path")
        if permitted(path,True) and item.get("blob_sha"):
            scores.setdefault(path,0)
    paths=sorted(scores,key=lambda p:(-scores[p],p))[:5]
    return paths,[{"path":p,"signals":sorted(details.get(p,set()))} for p in paths]
