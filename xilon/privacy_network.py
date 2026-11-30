"""Static evidence only; never contact discovered endpoints."""
import re
from urllib.parse import urlsplit

SENSITIVE={"ACCESS_FINE_LOCATION","ACCESS_COARSE_LOCATION","ACCESS_BACKGROUND_LOCATION",
"RECORD_AUDIO","CAMERA","READ_CONTACTS","WRITE_CONTACTS","READ_SMS","SEND_SMS",
"READ_CALL_LOG","READ_PHONE_STATE","READ_MEDIA_IMAGES","READ_MEDIA_VIDEO",
"READ_MEDIA_AUDIO","READ_EXTERNAL_STORAGE","MANAGE_EXTERNAL_STORAGE",
"QUERY_ALL_PACKAGES","BODY_SENSORS","ACTIVITY_RECOGNITION"}

def inspect(path,content,permissions=()):
    dependencies=[]
    endpoints=[]
    for number,line in enumerate(content.splitlines(),1):
        if line.lstrip().startswith(("//","#","*")):
            continue
        if path.endswith((".gradle",".gradle.kts",".toml")):
            for m in re.finditer(r'["\']([A-Za-z0-9_.-]+:[A-Za-z0-9_.-]+(?::[A-Za-z0-9_.+\-]+)?)["\']',line):
                dependencies.append({"coordinate":m.group(1),"line":number})
        for m in re.finditer(r'https?://[^\s"\'<>]+',line):
            try:
                u=urlsplit(m.group())
                if u.hostname and u.hostname not in {"schemas.android.com","www.w3.org","schemas.microsoft.com"}:
                    endpoints.append({"scheme":u.scheme,"host":u.hostname,"line":number})
            except ValueError:
                continue
    return {"declared_dependencies":dependencies[:100],"endpoint_candidates":endpoints[:100],
            "sensitive_permissions":sorted(p for p in permissions if p.rsplit(".",1)[-1] in SENSITIVE),
            "network_inventory_partial":len(dependencies)>100 or len(endpoints)>100,
            "resolved_dependencies_verified":False,"transmission_verified":False}
