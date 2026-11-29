"""Static evidence collection; never infer actual data handling from permissions alone."""
import re
import xml.etree.ElementTree as ET
from xilon.developer import Developer
from urllib.parse import quote

ANDROID = "{http://schemas.android.com/apk/res/android}"
SIGNALS = {
    "location":r"ACCESS_(?:FINE|COARSE|BACKGROUND)_LOCATION|FusedLocationProvider",
    "microphone":r"RECORD_AUDIO|AudioRecord",
    "camera":r"android.permission.CAMERA|CameraX",
    "analytics":r"FirebaseAnalytics|firebase-analytics|Amplitude",
    "advertising":r"play-services-ads|MobileAds|AD_ID",
    "network":r"android.permission.INTERNET|OkHttpClient|Retrofit",
    "storage":r"READ_MEDIA_|READ_EXTERNAL_STORAGE",
}

def inspect_text(path, content):
    result = {"path":path,"signals":[k for k,v in SIGNALS.items() if re.search(v,content,re.I)]}
    if path.endswith("AndroidManifest.xml"):
        root=ET.fromstring(content)
        result["permissions"]=sorted({e.get(ANDROID+"name") for e in root if e.tag.startswith("uses-permission") and e.get(ANDROID+"name")})
    return result

def audit(repository):
    dev=Developer(repository)
    branch=dev.call("GET","")["default_branch"]
    head=dev.call("GET","/git/ref/heads/"+quote(branch,safe="/"))["object"]["sha"]
    tree=dev.call("GET","/git/trees/"+head,params={"recursive":"1"})
    paths=sorted(e["path"] for e in tree["tree"] if e["type"]=="blob" and
                 (e["path"].endswith(("AndroidManifest.xml",".gradle",".gradle.kts","libs.versions.toml")) or
                  (e["path"].endswith((".kt",".java")) and re.search(r"privacy|consent|analytics|telemetry|location|network|permission",e["path"],re.I))))
    findings,errors=[],[]
    for path in paths[:40]:
        try:
            source=dev.read(path,head)
            findings.append(inspect_text(path,source["content"]))
        except Exception as exc:
            errors.append({"path":path,"error":type(exc).__name__})
    return {"repository":repository,"head":head,"findings":findings,"errors":errors,
            "partial":bool(tree.get("truncated")) or len(paths)>40 or bool(errors),
            "data_handling_verified":False,"requires_runtime_and_owner_verification":True}
