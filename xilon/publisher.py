import json
import os
import uuid
import time
from xilon.release import temporary_edit,inspect_bundle
from xilon.release_gate import check
from xilon.signature import verify

def init(store):
    store.db.execute("CREATE TABLE IF NOT EXISTS publication_plans (id TEXT PRIMARY KEY,payload TEXT NOT NULL,state TEXT NOT NULL)")
    store.db.commit()

def track_allowed(package,track):
    if track in ("internal","alpha","beta"):
        return
    if track!="production" or package not in os.getenv("XILON_PRODUCTION_DRAFT_PACKAGES","").split(","):
        raise ValueError("Canal neautorizat")

def ensure_available(store,package,sha,exclude=None):
    for row in store.db.execute("SELECT id,payload,state FROM publication_plans WHERE state IN ('prepared','validated','executing','reconciliation_required','draft_submitted')"):
        if row["id"]==exclude:
            continue
        other=json.loads(row["payload"])
        if other["package"]!=package:
            continue
        if row["state"] in ("prepared","validated") and time.time()-other.get("created",time.time())>86400:
            continue
        if row["state"] in ("executing","reconciliation_required") or other["sha256"]==sha:
            raise ValueError("Plan concurent sau artefact deja procesat")

def prepare(store,package,filename,track):
    track_allowed(package,track)
    evidence=check(store,package,filename)
    signature=verify(package,filename)
    if signature["sha256"]!=evidence["sha256"]:
        raise ValueError("Artefact schimbat")
    init(store)
    ensure_available(store,package,evidence["sha256"])
    with temporary_edit(package) as (edits,edit):
        before=edits.tracks().get(packageName=package,editId=edit,track=track).execute()
    payload={"package":package,"filename":filename,"track":track,"before":before,
             "sha256":evidence["sha256"],"certificate":signature["certificate_sha256"],"created":time.time()}
    key=uuid.uuid4().hex
    init(store)
    with store.db:
        store.db.execute("BEGIN IMMEDIATE")
        ensure_available(store,package,evidence["sha256"])
        store.db.execute("INSERT INTO publication_plans VALUES(?,?,'prepared')",(key,json.dumps(payload)))
    return {"id":key,**payload,"state":"prepared","published":False}

def require_fresh(payload):
    if time.time()-payload["created"]>86400:
        raise ValueError("Plan expirat")

def execute(store,key,submit=False):
    from googleapiclient.http import MediaFileUpload
    init(store)
    row=store.db.execute("SELECT payload,state FROM publication_plans WHERE id=?",(key,)).fetchone()
    if not row or row[1]!=("validated" if submit else "prepared"):
        raise ValueError("Plan absent sau stare invalidă")
    p=json.loads(row[0])
    track_allowed(p["package"],p["track"])
    require_fresh(p)
    evidence=check(store,p["package"],p["filename"])
    signature=verify(p["package"],p["filename"])
    path,sha=inspect_bundle(p["filename"])
    if sha!=p["sha256"] or evidence["sha256"]!=sha or signature["sha256"]!=sha or signature["certificate_sha256"]!=p["certificate"]:
        raise ValueError("Artefact sau certificat modificat")
    with store.db:
        store.db.execute("BEGIN IMMEDIATE")
        require_fresh(p)
        ensure_available(store,p["package"],sha,exclude=key)
        if store.db.execute("UPDATE publication_plans SET state='executing' WHERE id=? AND state=?",(key,row[1])).rowcount!=1:
            raise ValueError("Plan ocupat")
    try:
        with temporary_edit(p["package"]) as (edits,edit):
            args={"packageName":p["package"],"editId":edit}
            before=edits.tracks().get(**args,track=p["track"]).execute()
            if before!=p["before"]:
                raise ValueError("Canal modificat extern")
            bundle=edits.bundles().upload(**args,media_body=MediaFileUpload(str(path),mimetype="application/octet-stream",resumable=True)).execute()
            version=str(bundle["versionCode"])
            if submit and p.get("version_code")!=version:
                raise ValueError("Versiune diferită de validare")
            p["version_code"]=version
            with store.db:
                store.db.execute("UPDATE publication_plans SET payload=? WHERE id=? AND state='executing'",(json.dumps(p),key))
            # Preserve existing releases; add only a draft, never replace a live release.
            releases=list(before.get("releases",[]))
            if any(version in [str(v) for v in r.get("versionCodes",[])] for r in releases):
                raise ValueError("Versiune deja prezentă")
            releases.append({"versionCodes":[version],"status":"draft"})
            edits.tracks().update(**args,track=p["track"],body={"track":p["track"],"releases":releases}).execute()
            edits.validate(**args).execute()
            if submit:
                edits.commit(**args,changesNotSentForReview=True).execute()
        state="draft_submitted" if submit else "validated"
        p["version_code"]=version
    except Exception:
        with store.db:
            store.db.execute("UPDATE publication_plans SET state=? WHERE id=?",("reconciliation_required" if submit else "validation_failed",key))
        raise
    with store.db:
        store.db.execute("UPDATE publication_plans SET state=?,payload=? WHERE id=?",(state,json.dumps(p),key))
    return {"id":key,"state":state,"version_code":version,"track":p["track"],"published":False,"review_approved":False}

def status(store,key):
    init(store)
    row=store.db.execute("SELECT payload,state FROM publication_plans WHERE id=?",(key,)).fetchone()
    if not row:
        raise ValueError("Plan absent")
    return {"id":key,"state":row[1],**json.loads(row[0]),"review_approved":False}


def cancel(store,key):
    """Cancel only a local, unsubmitted plan; never touch remote edits."""
    init(store)
    with store.db:
        changed=store.db.execute("UPDATE publication_plans SET state='cancelled' WHERE id=? AND state IN ('prepared','validated','validation_failed')",(key,)).rowcount
        if changed!=1:
            raise ValueError("Plan absent sau anulare nesigură")
    return {"id":key,"state":"cancelled","remote_write":False}
