"""Read-only store identity and attribution evidence; no compliance claims."""
import re
import xml.etree.ElementTree as ET
from urllib.parse import quote,urlsplit
from xilon.developer import Developer
from xilon.release import inspect_listings

A="{http://schemas.android.com/apk/res/android}"

def inspect_text(path,content):
    result={"path":path}
    if path.endswith("AndroidManifest.xml"):
        root=ET.fromstring(content)
        app=root.find("application")
        if app is not None:
            result["identity"]={k:app.get(A+k) for k in ("label","icon","roundIcon")}
            result["launcher_overrides"]=[{"name":e.get(A+"name"),"label":e.get(A+"label"),"icon":e.get(A+"icon")} for e in app if e.tag in ("activity","activity-alias") and any(f.find("category[@"+A+"name='android.intent.category.LAUNCHER']") is not None for f in e.findall("intent-filter"))]
    elif path.endswith("strings.xml"):
        root=ET.fromstring(content)
        result["labels"]={e.get("name"):"".join(e.itertext())[:200] for e in root.findall("string") if e.get("name") and re.search(r"app_name|application_name|launcher_name",e.get("name"),re.I)}
    else:
        urls=set()
        for match in re.finditer(r'https://[A-Za-z0-9.-]+(?::[0-9]+)?(?:/[^\s"<>\\]*)?',content):
            u=urlsplit(match.group())
            if u.hostname:
                urls.add(u.hostname.lower())
        result["url_hosts"]=sorted(urls)[:50]
        result["attribution_lines"]=[i for i,line in enumerate(content.splitlines(),1) if re.search(r"attribution|disclaimer|not affiliated|non affiliat|government|official source|surs[ăa]",line,re.I)][:50]
    return result

def audit(repository,package,mode):
    dev=Developer(repository)
    branch=dev.call("GET","")["default_branch"]
    head=dev.call("GET","/git/ref/heads/"+quote(branch,safe="/"))["object"]["sha"]
    tree=dev.call("GET","/git/trees/"+head,params={"recursive":"1"})
    paths=sorted({e["path"] for e in tree["tree"] if e["type"]=="blob"})
    icons=[p for p in paths if re.search(r"/(?:mipmap|drawable)[^/]*/[^/]*(?:launcher|icon)[^/]*$",p,re.I)]
    selected=[p for p in paths if p.endswith(("AndroidManifest.xml","strings.xml"))] if mode=="identity" else [p for p in paths if p.endswith((".kt",".java",".xml",".md",".html")) and re.search(r"source|attribution|disclaimer|provider|government|about|privacy|strings\.xml",p,re.I)]
    findings=[];errors=[]
    for path in selected[:40]:
        try:
            s=dev.read(path,head)
            item=inspect_text(path,s["content"])
            item["blob_sha"]=s["sha"]
            findings.append(item)
        except Exception as exc:
            errors.append({"path":path,"error":type(exc).__name__})
    result={"repository":repository,"package":package,"head":head,"mode":mode,"findings":findings,"errors":errors,"partial":bool(tree.get("truncated")) or len(selected)>40 or bool(errors),"policy_verified":False,"publication_authorized":False}
    if mode=="identity":
        result["icon_candidates"]=icons[:100]
        result["partial"]=result["partial"] or len(icons)>100
        try:
            result["store_titles"]=[{"language":x.get("language"),"title":x.get("title")} for x in inspect_listings(package)["listings"]]
        except Exception as exc:
            result["store_error"]=type(exc).__name__
            result["partial"]=True
        result["installed_identity_verified"]=False
    else:
        result["source_accuracy_verified"]=False
    return result
