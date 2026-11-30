"""Restore an explicitly approved policy snapshot into an isolated draft PR."""
import os
import json
import re
import uuid
from urllib.parse import quote
from xilon.developer import Developer

def restore(package,repository):
    config=json.loads(os.getenv("XILON_PRIVACY_RESTORATIONS","{}")).get(package,{})
    path=config.get("path","")
    approved=config.get("approved_commit","")
    if not re.fullmatch(r"[a-f0-9]{40}",approved):
        raise ValueError("Commit de politică aprobat explicit necesar")
    if not re.fullmatch(r"[A-Za-z0-9_./-]+\.(?:html|md|txt)",path) or any(p in ("",".","..") for p in path.split("/")):
        raise ValueError("Cale politică invalidă")
    dev=Developer(repository)
    base=dev.call("GET","")["default_branch"]
    head=dev.call("GET","/git/ref/heads/"+quote(base,safe="/"))["object"]["sha"]
    original=dev.read(path,head)
    verified=dev.read(path,approved)
    if not verified["content"].strip():
        raise ValueError("Document aprobat gol")
    if original["sha"]==verified["sha"]:
        return {"state":"already_matches_approved_snapshot","publication_authorized":False}
    tree=dev.call("GET","/git/commits/"+head)["tree"]["sha"]
    new_tree=dev.call("POST","/git/trees",json={"base_tree":tree,"tree":[
        {"path":path,"mode":"100644","type":"blob","sha":verified["sha"]}]})["sha"]
    commit=dev.call("POST","/git/commits",json={"message":"Restore owner-approved privacy policy snapshot","tree":new_tree,"parents":[head]})["sha"]
    if dev.call("GET","/git/ref/heads/"+quote(base,safe="/"))["object"]["sha"]!=head:
        raise ValueError("Ramura de bază s-a modificat")
    branch="xilon/privacy-"+uuid.uuid4().hex
    dev.call("POST","/git/refs",json={"ref":"refs/heads/"+branch,"sha":commit})
    pr=dev.call("POST","/pulls",json={"title":"Restore approved privacy policy","head":branch,"base":base,"draft":True,"body":"Restores exact approved blob; current data practices and public deployment require verification."})
    return {"state":"draft_pr_created","package":package,"commit":commit,"pr":pr["html_url"],
            "approved_commit":approved,"policy_blob_sha":verified["sha"],
            "policy_verified":False,"publication_authorized":False}
