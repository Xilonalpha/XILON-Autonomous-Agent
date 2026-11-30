"""Conservative bilingual policy comparison; no inferred compliance or external writes."""
import re
from html.parser import HTMLParser
from xilon.developer import Developer
from xilon.data_safety import inventory

TERMS={
 "location":r"location|localizare|locație|locatie",
 "audio":r"microphone|audio|microfon",
 "photos_and_videos":r"photos?|camera|video|fotograf",
 "contacts":r"contacts?|contacte",
 "personal_info":r"personal (?:data|information)|date personale|account|conturi",
 "device_identifiers":r"device identifiers?|advertising id|identificatori",
 "app_activity":r"analytics|usage data|analitice|date de utilizare",
 "app_info_and_performance":r"crash|diagnostic|performance|performanță",
}
class VisibleText(HTMLParser):
    def __init__(self):
        super().__init__()
        self.parts=[]
        self.hidden=0
    def handle_starttag(self,tag,attrs):
        if tag in ("script","style"):
            self.hidden+=1
    def handle_endtag(self,tag):
        if tag in ("script","style"):
            self.hidden=max(0,self.hidden-1)
    def handle_data(self,data):
        if not self.hidden:
            self.parts.append(data)

def compare(report,policy):
    if not isinstance(policy,str) or not policy.strip() or len(policy)>250000:
        raise ValueError("Politică absentă sau prea mare")
    findings=[]
    for group in report["groups"]:
        category=group["category"]
        if not group["evidence"]:
            continue
        pattern=TERMS.get(category)
        if pattern and not re.search(pattern,policy,re.I):
            findings.append({"category":category,"state":"policy_topic_not_found",
                             "evidence":group["evidence"]})
    if re.search(r"we (?:do not|never) collect (?:any )?(?:personal )?data|nu colectăm (?:niciun fel de )?date",policy,re.I):
        signals=[g["category"] for g in report["groups"] if g["evidence"]]
        if signals:
            findings.append({"state":"no_collection_claim_requires_runtime_review","categories":signals})
    return {"findings":findings,"policy_verified":False,"runtime_verified":False,
            "publication_authorized":False,"partial":report["partial"],
            "state":"manual_verification_required"}

def audit(repository,path):
    if not re.fullmatch(r"[A-Za-z0-9_./-]+\.(?:html|md|txt)",path) or any(p in ("",".","..") for p in path.split("/")):
        raise ValueError("Cale politică invalidă")
    report=inventory(repository)
    source=Developer(repository).read(path,report["head"])
    content=source["content"]
    if len(content)>250000:
        raise ValueError("Politică prea mare")
    if path.endswith(".html"):
        parser=VisibleText()
        parser.feed(content)
        content=" ".join(parser.parts)
    return {**compare(report,content),"repository":repository,"head":report["head"],
            "policy_path":path,"policy_blob_sha":source["sha"],"published_policy_verified":False}
