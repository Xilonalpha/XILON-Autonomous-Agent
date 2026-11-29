"""Explicit owner-authorized listing changes with optimistic conflict checks."""
import hashlib
import json
import uuid
from xilon.release import temporary_edit

FIELDS = {"title":30,"shortDescription":80,"fullDescription":4000}

def fingerprint(value):
    return hashlib.sha256(json.dumps(value,sort_keys=True,ensure_ascii=False).encode()).hexdigest()

def validate_fields(fields):
    if not isinstance(fields,dict) or not fields or set(fields)-set(FIELDS):
        raise ValueError("Câmpuri de listare invalide")
    for key,value in fields.items():
        if not isinstance(value,str) or not value.strip() or len(value)>FIELDS[key]:
            raise ValueError("Text invalid: "+key)
    return fields

def init(store):
    store.db.execute("CREATE TABLE IF NOT EXISTS listing_changes (id TEXT PRIMARY KEY, payload TEXT NOT NULL, state TEXT NOT NULL)")
    store.db.commit()

def prepare(store,package,language,fields):
    import re
    validate_fields(fields)
    if not re.fullmatch(r"[a-z]{2,3}(?:-[A-Za-z0-9]{2,8})*",language):
        raise ValueError("Limbă invalidă")
    with temporary_edit(package) as (edits,edit):
        old=edits.listings().get(packageName=package,editId=edit,language=language).execute()
    payload={"package":package,"language":language,"before":old,"changes":fields,"fingerprint":fingerprint(old)}
    key=uuid.uuid4().hex
    init(store)
    with store.db:
        store.db.execute("INSERT INTO listing_changes VALUES(?,?,'prepared')",(key,json.dumps(payload,ensure_ascii=False)))
    return {"id":key,**payload,"state":"prepared","published":False}

def execute(store,key,commit=False):
    init(store)
    row=store.db.execute("SELECT payload,state FROM listing_changes WHERE id=?",(key,)).fetchone()
    if not row or row[1] not in ("prepared","validated"):
        raise ValueError("Plan absent sau deja procesat")
    if commit and row[1]!="validated":
        raise ValueError("Validează întâi planul")
    payload=json.loads(row[0])
    package,language=payload["package"],payload["language"]
    fields=validate_fields(payload["changes"])
    with store.db:
        changed=store.db.execute("UPDATE listing_changes SET state='executing' WHERE id=? AND state=?",(key,row[1])).rowcount
    if not changed:
        raise ValueError("Plan ocupat")
    try:
        with temporary_edit(package) as (edits,edit):
            old=edits.listings().get(packageName=package,editId=edit,language=language).execute()
            if fingerprint(old)!=payload["fingerprint"]:
                raise ValueError("Listarea s-a schimbat; creează un plan nou")
            edits.listings().patch(packageName=package,editId=edit,language=language,body=fields).execute()
            edits.validate(packageName=package,editId=edit).execute()
            if commit:
                # Commit consumes the edit; cleanup handles a missing edit.
                edits.commit(packageName=package,editId=edit).execute()
        state="submitted_edit" if commit else "validated"
    except Exception:
        state="reconciliation_required" if commit else "validation_failed"
        with store.db:
            store.db.execute("UPDATE listing_changes SET state=? WHERE id=?",(state,key))
        raise
    with store.db:
        store.db.execute("UPDATE listing_changes SET state=? WHERE id=?",(state,key))
    return {"id":key,"state":state,"review_approved":False,"publication_confirmed":False}
