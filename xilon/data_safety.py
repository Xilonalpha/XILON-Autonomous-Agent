"""Read-only Data Safety evidence; static signals are not declarations."""
from xilon.privacy_audit import audit

GROUPS={
    "location":("location",),
    "audio":("microphone",),
    "photos_and_videos":("camera","storage"),
    "contacts":("contacts",),
    "personal_info":("account","phone"),
    "device_identifiers":("identifiers","advertising"),
    "app_activity":("analytics",),
    "app_info_and_performance":("crash_reporting",),
}

def inventory(repository):
    report=audit(repository)
    groups=[]
    for category,signals in GROUPS.items():
        evidence=[]
        for item in report["findings"]:
            for signal in signals:
                if signal in item.get("signals",[]):
                    evidence.append({"path":item["path"],"blob_sha":item["blob_sha"],
                        "signal":signal,"lines":item.get("signal_lines",{}).get(signal,[])})
        groups.append({"category":category,"evidence":evidence,
            "collected":None,"shared":None,"required":None,"purpose":None,
            "state":"investigate" if evidence else "not_established"})
    permissions=[{"path":item["path"],"blob_sha":item["blob_sha"],
                  "permissions":item["permissions"]} for item in report["findings"] if "permissions" in item]
    network=[{"path":x["path"],"blob_sha":x["blob_sha"],"dependencies":x.get("declared_dependencies",[]),"endpoints":x.get("endpoint_candidates",[]),"sensitive_permissions":x.get("sensitive_permissions",[])} for x in report["findings"] if any(x.get(k) for k in ("declared_dependencies","endpoint_candidates","sensitive_permissions"))]
    return {"network_evidence":network,"repository":repository,"head":report["head"],"groups":groups,
            "permissions":permissions,"partial":report["partial"],
            "errors":report["errors"],"declarations_verified":False,
            "runtime_verified":False,"console_write":False,
            "required_checks":report["data_safety_checks"]}
