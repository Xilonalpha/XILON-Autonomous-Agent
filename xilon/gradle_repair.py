"""Deterministic, review-only Gradle version changes. Never executes build scripts."""
import re
from xilon.developer import Developer
from urllib.parse import quote

def replace_version(path,content,kind,old,new):
    if not re.fullmatch(r"(?:app/)?build\.gradle(?:\.kts)?",path):
        raise ValueError("Fișier Gradle neautorizat")
    if kind in ("targetSdk","compileSdk"):
        if not all(re.fullmatch(r"[1-9][0-9]{0,2}",str(v)) for v in (old,new)) or int(new)<=int(old):
            raise ValueError("Versiune SDK invalidă")
        pattern=rf"^(\s*{kind}(?:Version)?\s*(?:=\s*|\(\s*|\s+)){re.escape(str(old))}(\s*\)?\s*;?\s*)$"
    elif kind=="billing":
        if not all(re.fullmatch(r"\d+\.\d+\.\d+",str(v)) for v in (old,new)) or tuple(map(int,new.split(".")))<=tuple(map(int,old.split("."))):
            raise ValueError("Versiune Billing invalidă")
        pattern=rf"""^(\s*implementation\s*\(?\s*["']com\.android\.billingclient:billing(?:-ktx)?:){re.escape(old)}(["']\s*\)?\s*;?\s*)$"""
    else:
        raise ValueError("Tip neacceptat")
    if "/*" in content or '"""' in content or "'''" in content:
        raise ValueError("Context Gradle ambiguu; revizuire manuală")
    lines=content.splitlines(keepends=True)
    matches=[]
    for i,line in enumerate(lines):
        match=re.fullmatch(pattern,line.rstrip("\r\n"))
        if match:
            matches.append((i,match))
    if len(matches)!=1:
        raise ValueError("Declarație absentă sau ambiguă")
    i,match=matches[0]
    ending=lines[i][len(lines[i].rstrip("\r\n")):]
    lines[i]=match[1]+str(new)+match[2]+ending
    return "".join(lines)

def draft(repository,path,kind,old,new,expected_head):
    dev=Developer(repository)
    branch=dev.call("GET","")["default_branch"]
    head=dev.call("GET","/git/ref/heads/"+quote(branch,safe="/"))["object"]["sha"]
    if head!=expected_head:
        raise ValueError("Commit modificat")
    source=dev.read(path,head)
    updated=replace_version(path,source["content"],kind,old,new)
    return {"state":"gradle_review_required","repository":repository,"head":head,"path":path,"blob_sha":source["sha"],"kind":kind,"old":old,"new":new,"content":updated,"policy_verified":False,"ci_verified":False,"repository_writes":False}
