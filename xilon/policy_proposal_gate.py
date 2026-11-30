"""Conservative post-proposal checks for policy-specific source regressions."""
from xilon.billing_source_audit import inspect_text as billing
from xilon.privacy_audit import inspect_text as privacy
from xilon.developer import Developer

def identity_label_only(path,before,after):
    import xml.etree.ElementTree as ET
    import re
    if not path.endswith("/strings.xml"):
        return False
    old,new=ET.fromstring(before),ET.fromstring(after)
    if old.tag!="resources" or new.tag!="resources":
        return False
    def normalize(root):
        seen=set()
        for child in root:
            name=child.get("name","")
            if child.tag=="string" and name in ("app_name","application_name","launcher_name"):
                if name in seen or len(child) or not (child.text or "").strip():
                    raise ValueError("Etichetă ambiguă")
                seen.add(name)
                child.text=""
        return ET.tostring(root,encoding="unicode")
    return normalize(old)==normalize(new)

def localized_label_matches(path,before,after,titles):
    import re
    import xml.etree.ElementTree as ET
    match=re.search(r"/values-([a-z]{2,3})(?:-r([A-Z]{2}))?/strings\.xml$",path)
    if not match:
        return False
    language=match[1]+("-"+match[2] if match[2] else "")
    candidates=[x["title"] for x in titles if x.get("language")==language]
    if len(candidates)!=1:
        return False
    names={"app_name","application_name","launcher_name"}
    def labels(content):
        return {e.get("name"):e.text for e in ET.fromstring(content)
                if e.tag=="string" and e.get("name") in names}
    old,new=labels(before),labels(after)
    changed=[v for k,v in new.items() if old.get(k)!=v]
    return bool(changed) and all(v==candidates[0] for v in changed)

def validate(draft,categories,identity_titles=None):
    dev=Developer(draft["repository"])
    findings=[]
    for change in draft["changes"]:
        path=change["path"]
        before=dev.read(path,draft["head"])["content"]
        after=change["content"]
        if "listing_mismatch" in categories and not (identity_label_only(path,before,after) and localized_label_matches(path,before,after,identity_titles or [])):
            findings.append({"path":path,"reason":"identity_change_outside_existing_labels"})
        if categories & {"subscription_currency","subscription_general"}:
            def counts(content):
                return sum(x["signal"]=="literal_price" for x in billing(path,content)["findings"])
            if counts(after)>counts(before):
                findings.append({"path":path,"reason":"additional_literal_price"})
        if "privacy" in categories:
            old=set(privacy(path,before)["signals"])
            new=set(privacy(path,after)["signals"])
            for signal in sorted((new-old)&{"cleartext_url","tls_override","advertising","analytics","identifiers","contacts","phone"}):
                findings.append({"path":path,"reason":"new_privacy_signal","signal":signal})
    return {"state":"manual_review_required" if findings else "static_checks_passed","findings":findings,"runtime_verified":False,"policy_verified":False}
