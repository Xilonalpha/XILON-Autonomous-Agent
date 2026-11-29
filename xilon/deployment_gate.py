"""Read-only deployment gate; optional services never imply write authority."""
import json
from xilon.preflight import inspect
from xilon.security_audit import audit

def evaluate():
    local=inspect()
    security=audit()
    blockers=[]
    if not local["database_ready"]:
        blockers.append("database")
    for key,value in local["telegram"].items():
        if not value:
            blockers.append("telegram:"+key)
    for key,value in local["dependencies"].items():
        if not value:
            blockers.append("dependency:"+key)
    if not local["directories_writable"]["XILON_BACKUP_DIR"]:
        blockers.append("backup_directory")
    if not security["local_checks_passed"]:
        blockers.append("security_configuration")
    return {"local_activation_ready":not blockers,"blockers":blockers,"preflight":local,"security":security,"external_connections_verified":False,"publication_authorized":False}

if __name__=="__main__":
    result=evaluate()
    print(json.dumps(result,indent=2))
    raise SystemExit(0 if result["local_activation_ready"] else 1)
