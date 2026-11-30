"""Read-only public policy checks, restricted to configured GitHub Pages URLs."""
import os
import json
import re
import hashlib
from urllib.parse import urlsplit
import requests
from xilon.privacy_compare import VisibleText, compare
from xilon.data_safety import inventory
from xilon.developer import Developer

def normalize(content,html):
    if html:
        parser=VisibleText()
        parser.feed(content)
        content=" ".join(parser.parts)
    return " ".join(content.split())

def audit(package,repository,path):
    urls=json.loads(os.getenv("XILON_PRIVACY_URLS","{}"))
    url=urls.get(package,"")
    u=urlsplit(url)
    if (u.scheme!="https" or not re.fullmatch(r"[a-z0-9-]+\.github\.io",u.hostname or "")
        or u.netloc!=u.hostname or u.query or u.fragment or not u.path.startswith("/")):
        raise ValueError("URL GitHub Pages autorizat necesar")
    if not re.fullmatch(r"[A-Za-z0-9_./-]+\.(?:html|md|txt)",path) or any(p in ("",".","..") for p in path.split("/")):
        raise ValueError("Cale politică invalidă")
    with requests.Session() as session:
        session.trust_env=False
        with session.get(url,timeout=(5,15),stream=True,allow_redirects=False) as response:
            status=response.status_code
            if status!=200:
                return {"package":package,"http_status":status,"state":"page_not_verified","publication_authorized":False}
            mime=response.headers.get("Content-Type","").split(";")[0].strip().lower()
            if mime not in ("text/html","text/plain"):
                raise ValueError("Tip document neacceptat")
            body=bytearray()
            for chunk in response.iter_content(8192):
                body.extend(chunk)
                if len(body)>500000:
                    raise ValueError("Document prea mare")
            remote=normalize(body.decode("utf-8-sig"),mime=="text/html")
    report=inventory(repository)
    source=Developer(repository).read(path,report["head"])
    local=normalize(source["content"],path.endswith(".html"))
    return {**compare(report,remote),"package":package,"repository":repository,
            "head":report["head"],"policy_blob_sha":source["sha"],"http_status":200,
            "configured_url":url,"normalized_text_equal":local==remote,
            "remote_text_sha256":hashlib.sha256(remote.encode()).hexdigest(),
            "local_text_sha256":hashlib.sha256(local.encode()).hexdigest(),
            "console_url_verified":False,"publication_authorized":False}
