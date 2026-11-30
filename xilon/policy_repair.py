"""Policy repair drafts grounded in recorded incidents and immutable source snapshots."""
from xilon.batch_repair import allowed, propose
from xilon.account_guard import remediation_plan

SUPPORTED = {"subscription_currency","subscription_general","missing_sources","privacy","listing_mismatch"}

def draft(store, incident_id, package, discovery):
    plan = remediation_plan(store, incident_id)
    if package not in plan["packages"]:
        raise ValueError("Pachet neasociat incidentului")
    categories = {t["category"] for t in plan["tasks"]}
    if not categories or not categories <= SUPPORTED:
        raise ValueError("Incidentul necesită alt modul sau verificare manuală")
    from xilon.play_incident_audit import collect
    from xilon.policy_evidence_rank import rank
    import json
    evidence = discovery(store,incident_id,package)
    report=collect(store,incident_id,package,lambda *_: evidence)
    if any(x["state"]=="snapshot_changed" for x in report["audits"].values()):
        raise ValueError("Commitul s-a schimbat în timpul auditului")
    if "listing_mismatch" in categories:
        identity=report["audits"].get("identity",{})
        if identity.get("state")!="collected":
            raise ValueError("Audit identitate incomplet")
        titles=identity["evidence"].get("store_titles",[])
        if not titles or any(not x.get("title") or not x.get("language") for x in titles):
            raise ValueError("Titluri Google Play indisponibile")
    paths,signals=rank(report)
    if "listing_mismatch" in categories:
        paths=[p for p in paths if p.endswith("/strings.xml")]
    if not paths:
        raise ValueError("Nu există surse Kotlin/Java verificate")
    issue = "Incident Google Play neconfirmat în consolă. Analizează codul real; nu inventa surse, prețuri sau practici de confidențialitate. "
    issue += " ".join(" ".join(t["checks"]) for t in plan["tasks"])
    issue += " Indicii statice, nu încălcări confirmate: "+json.dumps(signals,ensure_ascii=False)[:1500]
    if "listing_mismatch" in categories:
        issue+=" Titluri reale Google Play: "+json.dumps(titles,ensure_ascii=False)[:1200]
        issue+=" Nu modifica package, componente, permisiuni sau pictograme; corectează numai etichete existente pe baza limbii confirmate."
    from xilon.evidence_links import correlate
    links=correlate(store,incident_id,package,lambda *_: evidence)
    if links["matches"]:
        ranked=list(dict.fromkeys(m["path"] for m in links["matches"] if allowed(m["path"])))
        paths=list(dict.fromkeys(ranked+paths))[:5]
        issue+=" Capturile AI sunt neconfirmate; verifică independent corespondențele literale din fișierele selectate."
    if "listing_mismatch" in categories:
        paths=[p for p in paths if p.endswith("/strings.xml")]
    result = propose(evidence["repository"],paths,issue[:4000],expected_head=evidence["head"],policy_xml=True)
    from xilon.policy_proposal_gate import validate
    gate=validate(result,categories,identity_titles=titles if "listing_mismatch" in categories else None)
    if gate["findings"]:
        raise ValueError("Propunerea introduce indicii noi de risc; necesită revizuire manuală")
    result["policy_static_gate"]=gate
    result.update({"incident_id":incident_id,"package":package,"policy_verified":False,"release_authorized":False,"audit_partial":report["partial"],"audit_states":{k:v["state"] for k,v in report["audits"].items()}})
    return result
