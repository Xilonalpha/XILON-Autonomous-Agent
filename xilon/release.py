import os
import json
import hashlib
import zipfile
from pathlib import Path
from contextlib import contextmanager
from xilon.play import package_allowed

def service(package):
    package_allowed(package)
    from google.oauth2 import service_account
    from googleapiclient.discovery import build
    credentials=service_account.Credentials.from_service_account_info(json.loads(os.environ["XILON_PLAY_CREDENTIALS"]),scopes=["https://www.googleapis.com/auth/androidpublisher"])
    return build("androidpublisher","v3",credentials=credentials,cache_discovery=False)

@contextmanager
def temporary_edit(package):
    api=service(package)
    edits=api.edits()
    edit=edits.insert(packageName=package,body={}).execute()["id"]
    try:
        yield edits,edit
    finally:
        try:
            edits.delete(packageName=package,editId=edit).execute()
        except Exception as exc:
            if getattr(getattr(exc,"resp",None),"status",None) not in (404,410):
                raise

def inspect_tracks(package):
    with temporary_edit(package) as (edits,edit):
        data=edits.tracks().list(packageName=package,editId=edit).execute()
        return {"tracks":data.get("tracks",[]),"published_by_agent":False}

def inspect_listings(package):
    with temporary_edit(package) as (edits,edit):
        data=edits.listings().list(packageName=package,editId=edit).execute()
        return {"listings":data.get("listings",[])}

def inspect_bundle(filename):
    root=Path(os.environ["XILON_ARTIFACT_DIR"]).resolve(strict=True)
    if Path(filename).name!=filename or not filename.endswith(".aab"):
        raise ValueError("Nume AAB invalid")
    path=(root/filename).resolve(strict=True)
    if path.parent!=root or not path.is_file() or path.stat().st_size>500*1024*1024:
        raise ValueError("Artefact invalid")
    with zipfile.ZipFile(path) as z:
        names=set(z.namelist())
        if not {"BundleConfig.pb","base/manifest/AndroidManifest.xml"}<=names:
            raise ValueError("Structură AAB invalidă")
    digest=hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda:f.read(1024*1024),b""):
            digest.update(chunk)
    return path,digest.hexdigest()

def validate_upload(package,filename,expected_sha):
    from googleapiclient.http import MediaFileUpload
    package_allowed(package)
    path,sha=inspect_bundle(filename)
    if sha!=expected_sha:
        raise ValueError("SHA256 diferit")
    with temporary_edit(package) as (edits,edit):
        bundle=edits.bundles().upload(packageName=package,editId=edit,media_body=MediaFileUpload(str(path),mimetype="application/octet-stream",resumable=True)).execute()
        edits.validate(packageName=package,editId=edit).execute()
        return {"version_code":bundle.get("versionCode"),"sha256":sha,"state":"temporary_edit_validated","published":False}
