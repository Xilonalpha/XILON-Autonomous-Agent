import os
import json
import tempfile
import zipfile
import shutil
from pathlib import Path
import requests
from xilon.developer import Developer
from xilon.pipeline import init
from xilon.release import inspect_bundle

LIMIT=500*1024*1024

def verified_run(store,key):
    init(store)
    row=store.db.execute("SELECT * FROM pipelines WHERE id=?",(key,)).fetchone()
    if not row or row["state"]!="ci_passed":
        raise ValueError("Pipeline fără CI validat")
    evidence=json.loads(row["evidence"])
    run_id=evidence["observation"]["id"]
    dev=Developer(row["repository"])
    run=dev.call("GET",f"/actions/runs/{run_id}")
    if (run.get("head_sha"),run.get("head_branch"),run.get("status"),run.get("conclusion"),run.get("event"))!=(evidence["commit"],evidence["branch"],"completed","success","workflow_dispatch"):
        raise ValueError("Proveniență CI invalidă")
    return dev,run_id,evidence

def inventory(store,key):
    dev,run_id,evidence=verified_run(store,key)
    data=dev.call("GET",f"/actions/runs/{run_id}/artifacts",params={"per_page":100})
    return {"pipeline":key,"run_id":run_id,"commit":evidence["commit"],
            "artifacts":[{k:a.get(k) for k in ("id","name","size_in_bytes","expired","digest")} for a in data["artifacts"]],
            "partial":data.get("total_count",0)>100}

def select_bundle(archive):
    entries=[i for i in archive.infolist() if not i.is_dir() and i.filename.endswith(".aab")]
    if len(entries)!=1 or not 0<entries[0].file_size<=LIMIT:
        raise ValueError("Artefactul trebuie să conțină exact un AAB valid ca dimensiune")
    return entries[0]

def download(store,key,artifact_id):
    if type(artifact_id) is not int or artifact_id<=0:
        raise ValueError("ID artefact invalid")
    dev,run_id,evidence=verified_run(store,key)
    data=inventory(store,key)
    item=next((a for a in data["artifacts"] if a["id"]==artifact_id),None)
    if not item or item["expired"] or not 0<item["size_in_bytes"]<=LIMIT:
        raise ValueError("Artefact absent, expirat sau prea mare")
    root=Path(os.environ["XILON_ARTIFACT_DIR"]).resolve(strict=True)
    name=f"{key}-{artifact_id}.aab"
    target=root/name
    if target.exists():
        raise ValueError("Artefact deja existent; nu suprascriu")
    import hashlib
    digest=hashlib.sha256()
    with tempfile.TemporaryDirectory(dir=root) as temp:
        archive_path=Path(temp)/"artifact.zip"
        with requests.get(dev.base+f"/actions/artifacts/{artifact_id}/zip",headers=dev.headers,stream=True,timeout=(15,60)) as response:
            response.raise_for_status()
            total=0
            with archive_path.open("wb") as out:
                for chunk in response.iter_content(1024*1024):
                    total+=len(chunk)
                    if total>LIMIT:
                        raise ValueError("Descărcare prea mare")
                    digest.update(chunk)
                    out.write(chunk)
        expected=item.get("digest")
        if expected and expected!="sha256:"+digest.hexdigest():
            raise ValueError("Digest GitHub diferit")
        with zipfile.ZipFile(archive_path) as archive:
            entry=select_bundle(archive)
            staged=Path(temp)/"bundle.aab"
            with archive.open(entry) as src, staged.open("wb") as out:
                shutil.copyfileobj(src,out,1024*1024)
            with zipfile.ZipFile(staged) as bundle:
                if not {"BundleConfig.pb","base/manifest/AndroidManifest.xml"}<=set(bundle.namelist()):
                    raise ValueError("Structură AAB invalidă")
            os.link(staged,target)
    _,sha=inspect_bundle(name)
    store.db.execute("CREATE TABLE IF NOT EXISTS release_artifacts (filename TEXT PRIMARY KEY, evidence TEXT NOT NULL)")
    result={"filename":name,"sha256":sha,"pipeline":key,"run_id":run_id,"commit":evidence["commit"],
            "artifact_id":artifact_id,"archive_digest_verified":bool(expected),"signature_verified":False}
    with store.db:
        store.db.execute("INSERT INTO release_artifacts VALUES(?,?)",(name,json.dumps(result)))
    return result
