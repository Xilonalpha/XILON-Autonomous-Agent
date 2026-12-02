"""Evidence-only campaign trend analysis."""
from xilon.work_social_metrics import history

def analyze(store,key):
    report=history(store,key)
    samples=report["samples"]
    result={"id":key,"package":report["package"],"partial":True,
            "install_attribution_verified":False,"publication_authorized":False,
            "last_error":report["last_error"],"trends":{}}
    if len(samples)<2:
        return {**result,"state":"insufficient_observations","recommendation":"collect_more_observations"}
    a,b=samples[:2]
    if a.get("remote_id")!=b.get("remote_id") or a.get("platform")!=b.get("platform"):
        return {**result,"state":"incomparable_observations"}
    elapsed=a.get("observed_at",0)-b.get("observed_at",0)
    if elapsed<=0:
        return {**result,"state":"incomparable_observations"}
    for metric in a["metrics"].keys() & b["metrics"].keys():
        current,previous=a["metrics"][metric],b["metrics"][metric]
        if type(current) is not int or type(previous) is not int or min(current,previous)<0:
            continue
        result["trends"][metric]={"previous":previous,"current":current,"delta":current-previous}
    return {**result,"state":"observed_trends" if result["trends"] else "insufficient_observations",
            "elapsed_seconds":elapsed,"recommendation":"review_content_and_collect_more_observations",
            "causal_effect_verified":False}
