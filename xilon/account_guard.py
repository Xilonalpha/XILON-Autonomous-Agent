import json
from datetime import date

CHECKS = {
    "android_billing": ["Verifică oferta și prețul localizat", "Testează checkout în țările afectate"],
    "store_and_android": ["Compară resursele instalate cu listările", "Verifică toate localizările"],
    "store_and_sources": ["Inventariază furnizorii reali", "Verifică URL-urile oficiale și disclaimerul"],
    "privacy_website_and_console": ["Verifică accesul direct la politica publică", "Verifică declarația App content"],
    "privacy_audit": ["Inventariază fluxurile de date reale", "Compară politica și Data safety"],
    "android_dependencies": ["Identifică versiunea SDK", "Testează compatibilitatea actualizării"],
    "account_console": ["Verifică obligația în cont", "Solicită titularului informațiile juridice necesare"],
}

def records(store):
    store.db.execute("CREATE TABLE IF NOT EXISTS play_incidents (id TEXT PRIMARY KEY, assessment TEXT NOT NULL, detected REAL NOT NULL)")
    return [json.loads(r[0]) for r in store.db.execute("SELECT assessment FROM play_incidents ORDER BY detected DESC")]

def account_report(store, today=None):
    today = today or date.today()
    result = []
    for record in records(store):
        assessment = record["assessment"]
        if assessment.get("scope") != "account":
            continue
        deadlines = [{"date":d,"days_remaining":(date.fromisoformat(d)-today).days}
                     for d in assessment.get("deadline_candidates",[])]
        result.append({"id":record["id"],"subject":record["subject"],"deadlines":deadlines,
                       "state":"requires_console_verification",
                       "owner_declaration":assessment.get("requires_owner_declaration",False)})
    return {"account_obligations":result,"console_verified":False}

def remediation_plan(store, incident_id):
    record = next((r for r in records(store) if r["id"]==incident_id),None)
    if not record:
        raise ValueError("Incident absent")
    tasks = []
    for match in record["assessment"]["matches"]:
        destination = match.get("destination","unknown")
        tasks.append({"category":match["category"],"destination":destination,
                      "checks":CHECKS.get(destination,["Clasificare manuală necesară"]),
                      "requires_build":destination in ("android_billing","android_dependencies","store_and_android","store_and_sources","privacy_audit"),
                      "state":"pending_verification"})
    return {"incident_id":incident_id,"packages":record["packages"],"tasks":tasks,
            "attachments":record.get("attachments",[]),"release_authorized":False,
            "state":"plan_only"}
