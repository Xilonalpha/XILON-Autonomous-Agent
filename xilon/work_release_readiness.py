from xilon.remediation_flow import status
from xilon.release_gate import check

def inspect(store,key,project):
    flow=status(store,key)
    project(flow["package"])
    result={"id":key,"package":flow["package"],"state":flow["state"],
            "publication_authorized":False,"policy_approval_verified":False,
            "ready_for_draft":False}
    if flow["state"]!="validated":
        return {**result,"blockers":["remediation_not_validated"]}
    artifact=flow.get("artifact",{})
    validation=flow.get("validation",{})
    sha=artifact.get("sha256")
    if not sha or not artifact.get("filename") or not flow.get("pipeline"):
        return {**result,"blockers":["artifact_evidence_missing"]}
    if (validation.get("sha256")!=sha or validation.get("pipeline")!=flow["pipeline"]
        or validation.get("signature_verified") is not True
        or validation.get("state")!="temporary_edit_validated"
        or not validation.get("version_code")):
        return {**result,"blockers":["validation_evidence_incompatible"]}
    try:
        evidence=check(store,flow["package"],artifact["filename"])
    except Exception as exc:
        return {**result,"blockers":["release_gate_failed"],"error":type(exc).__name__}
    if evidence.get("sha256")!=sha or evidence.get("pipeline")!=flow["pipeline"]:
        return {**result,"blockers":["artifact_provenance_changed"]}
    return {**result,"ready_for_draft":True,"blockers":[],"version_code":validation["version_code"],"sha256":sha}
