"""Static billing evidence, never a claim of checkout compliance."""
import re
from xilon.developer import Developer
from urllib.parse import quote

SIGNALS={
    "localized_price":r"\bformattedPrice\b",
    "currency_code":r"\bpriceCurrencyCode\b",
    "pricing_phases":r"\bpricingPhases\b",
    "offer_token":r"\b(?:offerToken|setOfferToken)\b",
    "billing_period":r"\bbillingPeriod\b",
    "launch_checkout":r"\blaunchBillingFlow\b",
    "literal_price":r'["\x27](?:[$€£]\s*\d+(?:[.,]\d+)?|\d+(?:[.,]\d+)?\s*(?:USD|EUR|GBP|€|\$))["\x27]',
}

def inspect_text(path,content):
    findings=[]
    for number,line in enumerate(content.splitlines(),1):
        for name,pattern in SIGNALS.items():
            if re.search(pattern,line):
                findings.append({"signal":name,"line":number})
    return {"path":path,"findings":findings[:100],"partial":len(findings)>100}

def audit(repository):
    dev=Developer(repository)
    branch=dev.call("GET","")["default_branch"]
    head=dev.call("GET","/git/ref/heads/"+quote(branch,safe="/"))["object"]["sha"]
    tree=dev.call("GET","/git/trees/"+head,params={"recursive":"1"})
    paths=sorted({e["path"] for e in tree["tree"] if e["type"]=="blob" and e["path"].endswith((".kt",".java",".xml")) and re.search(r"billing|subscription|paywall|premium|purchase|pricing|strings\.xml",e["path"],re.I)})
    findings=[]
    errors=[]
    for path in paths[:40]:
        try:
            source=dev.read(path,head)
            item=inspect_text(path,source["content"])
            item["blob_sha"]=source["sha"]
            findings.append(item)
        except Exception as exc:
            errors.append({"path":path,"error":type(exc).__name__})
    return {"repository":repository,"head":head,"billing_findings":findings,"errors":errors,
        "partial":bool(tree.get("truncated")) or len(paths)>40 or bool(errors) or any(x["partial"] for x in findings),
        "checkout_verified":False,"policy_verified":False,"writes_performed":False,
        "required_checks":["Compare displayed price with selected offer pricing phase and currency","Verify offer token used in checkout","Test localized prices and renewal terms on device"]}
