"""Local configuration audit. Never return credential values."""
import os
import json
import re
import stat
from xilon.ai import PROVIDERS

def audit(env=None):
    env=os.environ if env is None else env
    findings=[]
    def issue(code,key):
        findings.append({"code":code,"setting":key})
    def values(key):
        return {v.strip() for v in env.get(key,"").split(",") if v.strip()}
    def mapping(key):
        try:
            value=json.loads(env.get(key,"{}"))
            if not isinstance(value,dict):
                raise ValueError()
            return value
        except (ValueError,TypeError):
            issue("invalid_mapping",key)
            return {}
    repos=values("XILON_REPOSITORIES")
    packages=values("XILON_PACKAGES")
    workflows=values("XILON_WORKFLOWS")
    for repo in repos:
        if not re.fullmatch(r"[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+",repo):
            issue("invalid_repository","XILON_REPOSITORIES")
    for package,repo in mapping("XILON_PACKAGE_REPOSITORIES").items():
        if package not in packages or not isinstance(repo,str) or repo not in repos:
            issue("unapproved_mapping","XILON_PACKAGE_REPOSITORIES")
    for entry in workflows:
        repo,sep,workflow=entry.partition(":")
        if not sep or repo not in repos or not re.fullmatch(r"[A-Za-z0-9_.-]+\.ya?ml",workflow):
            issue("invalid_workflow","XILON_WORKFLOWS")
    if values("XILON_PRODUCTION_DRAFT_PACKAGES")-packages:
        issue("unapproved_package","XILON_PRODUCTION_DRAFT_PACKAGES")
    for provider in PROVIDERS:
        prefix="XILON_"+provider.upper()+"_"
        for suffix,default in (("DAILY_REQUESTS","100"),("RPM","5"),("DAILY_TOKENS","50000")):
            try:
                if int(env.get(prefix+suffix,default))<=0:
                    raise ValueError()
            except (ValueError,TypeError):
                issue("invalid_quota",prefix+suffix)
    if values("XILON_FREE_PROVIDERS")-set(PROVIDERS):
        issue("unknown_provider","XILON_FREE_PROVIDERS")
    if values("XILON_SOCIAL_ENABLED")-values("XILON_SOCIAL_NO_COST_CONFIRMED"):
        issue("missing_cost_attestation","XILON_SOCIAL_NO_COST_CONFIRMED")
    for key in ("XILON_DB","XILON_ENV_FILE"):
        path=env.get(key)
        if path and os.path.exists(path):
            try:
                if stat.S_IMODE(os.stat(path).st_mode)&0o077:
                    issue("group_or_other_access",key)
            except OSError:
                issue("permission_check_failed",key)
    return {"findings":findings,"local_checks_passed":not findings,"remote_permissions_verified":False,"billing_verified":False}
