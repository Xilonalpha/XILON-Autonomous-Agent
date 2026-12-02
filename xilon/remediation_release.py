"""Explicit bridge from a validated remediation to a Play draft plan."""
from xilon.remediation_flow import status
from xilon.release_gate import check
from xilon.publisher import prepare

def prepare_release(store,key,track):
    flow=status(store,key)
    if flow["state"]!="validated":
        raise ValueError("Remediere nevalidată")
    filename=flow["artifact"]["filename"]
    evidence=check(store,flow["package"],filename)
    if evidence["pipeline"]!=flow["pipeline"]:
        raise ValueError("Proveniență diferită")
    validation=flow.get("validation",{})
    sha=flow["artifact"].get("sha256")
    if (not sha or evidence.get("sha256")!=sha
        or validation.get("sha256")!=sha
        or validation.get("pipeline")!=flow["pipeline"]
        or validation.get("signature_verified") is not True
        or validation.get("state")!="temporary_edit_validated"
        or not validation.get("version_code")):
        raise ValueError("Dovezi de validare incompatibile")
    plan=prepare(store,flow["package"],filename,track)
    if plan.get("sha256")!=sha or plan.get("package")!=flow["package"] or plan.get("track")!=track:
        from xilon.publisher import cancel
        cancel(store,plan["id"])
        raise ValueError("Plan incompatibil cu remedierea")
    return {"remediation":key,"publication_plan":plan,"publication_authorized":False,"policy_approval_verified":False}
