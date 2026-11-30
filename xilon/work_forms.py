"""Inspect form metadata and prepare local drafts without filling or submitting."""
import os
from urllib.parse import urlsplit

def fields(page):
    return page.locator("input,textarea,select").evaluate_all("""els => els.filter(e=>e.getClientRects().length && !e.disabled && !e.readOnly && (e.tagName==='TEXTAREA'||e.tagName==='SELECT'||['text','search','url'].includes(e.type))).slice(0,40).map(e=>({
        tag:e.tagName.toLowerCase(),type:e.type,label:(e.getAttribute('aria-label')||Array.from(e.labels||[]).map(l=>l.innerText).join(' ')||e.placeholder||'').slice(0,120),
        max_length:e.maxLength>0?e.maxLength:null,required:e.required
    }))""")

def prepare(page,decision):
    if os.getenv("XILON_WORK_FORM_DRAFTS")!="1":
        raise ValueError("Schițe formulare dezactivate")
    current=fields(page)
    changes=decision.get("changes")
    if not isinstance(changes,list) or not 1<=len(changes)<=10:
        raise ValueError("Modificări invalide")
    seen=set()
    draft=[]
    for change in changes:
        if not isinstance(change,dict):
            raise ValueError("Modificare invalidă")
        index=change.get("index")
        if type(index) is not int or not 0<=index<len(current) or index in seen:
            raise ValueError("Index invalid sau duplicat")
        field=current[index]
        if field!=change.get("target") or field["tag"]=="select":
            raise ValueError("Câmp schimbat sau nesuportat")
        value=change.get("value")
        if not isinstance(value,str) or len(value)>min(field["max_length"] or 4000,4000) or (field["required"] and not value.strip()):
            raise ValueError("Valoare invalidă")
        if any(ord(c)<32 and c not in "\n\t" for c in value):
            raise ValueError("Caractere invalide")
        seen.add(index)
        draft.append({"index":index,"field":field,"value":value})
    url=urlsplit(page.url)
    return {"state":"form_draft_unverified","origin":url.scheme+"://"+url.netloc,"changes":draft,"submitted":False,"applied":False}
