import json
import os
import subprocess
from xilon.release import inspect_bundle,validate_upload
from xilon.pipeline import init
from xilon.play import package_allowed

def check(store,package,filename):
    package_allowed(package)
    init(store)
    store.db.execute("CREATE TABLE IF NOT EXISTS release_artifacts (filename TEXT PRIMARY KEY, evidence TEXT NOT NULL)")
    row=store.db.execute("SELECT evidence FROM release_artifacts WHERE filename=?",(filename,)).fetchone()
    if not row:
        raise ValueError("Artefact fără proveniență înregistrată")
    evidence=json.loads(row[0])
    pipeline=store.db.execute("SELECT repository,state,evidence FROM pipelines WHERE id=?",(evidence["pipeline"],)).fetchone()
    mapping=json.loads(os.getenv("XILON_PACKAGE_REPOSITORIES","{}"))
    if not pipeline or pipeline["repository"]!=mapping.get(package) or pipeline["state"]!="ci_passed" or json.loads(pipeline["evidence"])["commit"]!=evidence["commit"]:
        raise ValueError("Artefactul nu corespunde aplicației și pipeline-ului")
    path,sha=inspect_bundle(filename)
    if sha!=evidence["sha256"]:
        raise ValueError("Artefact modificat")
    return {"package":package,**evidence,"state":"provenance_checked","release_authorized":False}

def validate(store,package,filename):
    evidence=check(store,package,filename)
    from xilon.signature import verify
    signature=verify(package,filename)
    if signature["sha256"]!=evidence["sha256"]:
        raise ValueError("Artefact schimbat")
    result=validate_upload(package,filename,evidence["sha256"])
    return {**evidence,**signature,**result,"release_authorized":False}
