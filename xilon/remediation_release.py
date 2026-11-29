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
    plan=prepare(store,flow["package"],filename,track)
    return {"remediation":key,"publication_plan":plan,"publication_authorized":False,"policy_approval_verified":False}
