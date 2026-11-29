"""Read-only local deployment checks; never contacts external services."""
import os
import shutil
import json
import importlib.util
from pathlib import Path

def inspect():
    checks={}
    for name in ("requests","google.auth","googleapiclient","PIL","requests_oauthlib"):
        try:
            checks[name]=importlib.util.find_spec(name) is not None
        except (ImportError,ValueError):
            checks[name]=False
    directories={}
    for name in ("XILON_ARTIFACT_DIR","XILON_MEDIA_DIR","XILON_BACKUP_DIR"):
        value=os.getenv(name)
        directories[name]=bool(value and Path(value).is_dir() and os.access(value,os.W_OK|os.X_OK))
    credentials={}
    for name in ("XILON_GMAIL_CREDENTIALS","XILON_PLAY_CREDENTIALS","XILON_YOUTUBE_CREDENTIALS","XILON_PACKAGE_REPOSITORIES","XILON_UPLOAD_CERT_SHA256"):
        value=os.getenv(name)
        try:
            credentials[name]="valid_object" if value and isinstance(json.loads(value),dict) and json.loads(value) else "missing_or_invalid"
        except ValueError:
            credentials[name]="invalid_json"
    return {"dependencies":checks,"directories_writable":directories,"json_configuration":credentials,
            "tools":{name:bool(shutil.which(name)) for name in ("ffmpeg","ffprobe","jarsigner","keytool")},
            "external_connections_verified":False}

if __name__=="__main__":
    print(json.dumps(inspect(),indent=2))
