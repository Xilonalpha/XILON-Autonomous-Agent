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
    "contacts":r"READ_CONTACTS|ContactsContract",
    "phone":r"READ_PHONE_STATE|READ_CALL_LOG|READ_SMS",
    "identifiers":r"AdvertisingIdClient|ANDROID_ID|FirebaseInstallations",
    "account":r"FirebaseAuth|GoogleSignIn|AccountManager",
    "crash_reporting":r"FirebaseCrashlytics|Sentry",
    "cleartext_url":r"http://(?!schemas\\.android\\.com|www\\.w3\\.org)",
    "tls_override":r"X509TrustManager|HostnameVerifier|checkServerTrusted",
    "local_storage":r"SharedPreferences|RoomDatabase|SQLiteDatabase",
    "encryption":r"AndroidKeyStore|EncryptedSharedPreferences|Cipher\\.getInstance",
}

def inspect_text(path, content):
    result = {"path":path,"signals":[k for k,v in SIGNALS.items() if re.search(v,content,re.I)]}
    result["signal_lines"]={k:[i for i,line in enumerate(content.splitlines(),1) if re.search(v,line,re.I)][:20] for k,v in SIGNALS.items() if k in result["signals"]}
    if path.endswith("AndroidManifest.xml"):
        root=ET.fromstring(content)
        result["permissions"]=sorted({e.get(ANDROID+"name") for e in root if e.tag.startswith("uses-permission") and e.get(ANDROID+"name")})
        app=root.find("application")
        if app is not None:
            result["application_flags"]={k:app.get(ANDROID+k) for k in ("allowBackup","usesCleartextTraffic","networkSecurityConfig","dataExtractionRules","fullBackupContent")}
            result["exported_components"]=[{"type":e.tag,"name":e.get(ANDROID+"name"),"exported":e.get(ANDROID+"exported")} for e in app if e.tag in ("activity","activity-alias","service","receiver","provider") and e.get(ANDROID+"exported")=="true"]
    if path.endswith(".xml") and not path.endswith("AndroidManifest.xml"):
        root=ET.fromstring(content)
        if root.tag=="network-security-config":
            result["cleartext_rules"]=[{"tag":e.tag,"permitted":e.get("cleartextTrafficPermitted")} for e in root.iter() if e.get("cleartextTrafficPermitted") is not None]
    from xilon.privacy_network import inspect
    result.update(inspect(path,content,result.get("permissions",[])))
    return result

def audit(repository):
    dev=Developer(repository)
    branch=dev.call("GET","")["default_branch"]
    head=dev.call("GET","/git/ref/heads/"+quote(branch,safe="/"))["object"]["sha"]
    tree=dev.call("GET","/git/trees/"+head,params={"recursive":"1"})
    paths=sorted(e["path"] for e in tree["tree"] if e["type"]=="blob" and
                 (e["path"].endswith(("AndroidManifest.xml",".gradle",".gradle.kts","libs.versions.toml","network_security_config.xml","data_extraction_rules.xml","backup_rules.xml")) or
                  (e["path"].endswith((".kt",".java")) and re.search(r"privacy|consent|analytics|telemetry|location|network|permission|auth|account|storage|database|upload|api|crash|backup",e["path"],re.I))))
    findings,errors=[],[]
    for path in paths[:40]:
        try:
            source=dev.read(path,head)
            item=inspect_text(path,source["content"])
            item["blob_sha"]=source["sha"]
            findings.append(item)
        except Exception as exc:
            errors.append({"path":path,"error":type(exc).__name__})
    return {"repository":repository,"head":head,"findings":findings,"errors":errors,
            "partial":bool(tree.get("truncated")) or len(paths)>40 or bool(errors) or any(x.get("network_inventory_partial") for x in findings),
            "data_handling_verified":False,"requires_runtime_and_owner_verification":True,
            "data_safety_checks":["Actual collection and sharing by app and SDKs","Encryption in transit","Retention and deletion","Optional versus required collection","Compare public privacy policy and Console declarations"],"console_verified":False}
