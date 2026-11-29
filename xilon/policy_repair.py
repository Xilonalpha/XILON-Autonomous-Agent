"""Policy repair drafts grounded in recorded incidents and immutable source snapshots."""
from xilon.batch_repair import allowed, propose
from xilon.account_guard import remediation_plan

SUPPORTED = {"subscription_currency","subscription_general","missing_sources","privacy"}

def draft(store, incident_id, package, discovery):
    plan = remediation_plan(store, incident_id)
    if package not in plan["packages"]:
        raise ValueError("Pachet neasociat incidentului")
    categories = {t["category"] for t in plan["tasks"]}
    if not categories or not categories <= SUPPORTED:
        raise ValueError("Incidentul necesită alt modul sau verificare manuală")
    evidence = discovery(store,incident_id,package)
    paths = [c["path"] for c in evidence["candidates"] if allowed(c["path"])][:5]
    if not paths:
        raise ValueError("Nu există surse Kotlin/Java verificate")
    issue = "Incident Google Play neconfirmat în consolă. Analizează codul real; nu inventa surse, prețuri sau practici de confidențialitate. "
    issue += " ".join(" ".join(t["checks"]) for t in plan["tasks"])
    result = propose(evidence["repository"],paths,issue[:4000],expected_head=evidence["head"])
    result.update({"incident_id":incident_id,"package":package,"policy_verified":False,"release_authorized":False})
    return result
