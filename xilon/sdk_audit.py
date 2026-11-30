"""Inspect literal Android SDK and Billing declarations without executing Gradle."""
import re
from urllib.parse import quote
from xilon.developer import Developer

def inspect_text(path,content):
    findings=[]
    for i,line in enumerate(content.splitlines(),1):
        if line.lstrip().startswith(("//","#","/*","*")):
            continue
        for match in re.finditer(r'\b(compileSdk(?:Version)?|targetSdk(?:Version)?|minSdk(?:Version)?)\s*(?:=|\()?\s*(\d+)\b',line):
            findings.append({"kind":match[1],"value":int(match[2]),"line":i})
        for match in re.finditer(r'com\.android\.billingclient:billing(?:-ktx)?:([0-9][0-9A-Za-z.-]*)',line):
            findings.append({"kind":"billing","value":match[1],"line":i})
    return {"path":path,"findings":findings[:100],"partial":len(findings)>100}

def audit(repository):
    dev=Developer(repository)
    branch=dev.call("GET","")["default_branch"]
    head=dev.call("GET","/git/ref/heads/"+quote(branch,safe="/"))["object"]["sha"]
    tree=dev.call("GET","/git/trees/"+head,params={"recursive":"1"})
    paths=sorted({e["path"] for e in tree["tree"] if e["type"]=="blob" and e["path"].split("/")[-1] in ("build.gradle","build.gradle.kts","libs.versions.toml")})
    findings=[];errors=[]
    for path in paths[:40]:
        try:
            source=dev.read(path,head)
            item=inspect_text(path,source["content"])
            item["blob_sha"]=source["sha"]
            findings.append(item)
        except Exception as exc:
            errors.append({"path":path,"error":type(exc).__name__})
    return {"repository":repository,"head":head,"findings":findings,"errors":errors,"partial":bool(tree.get("truncated")) or len(paths)>40 or bool(errors) or any(x["partial"] for x in findings),"resolved_dependencies_verified":False,"policy_verified":False,"required_checks":["Resolve version catalog and Gradle properties","Inspect merged manifest and resolved dependency graph","Verify current Play requirements and run CI"]}
