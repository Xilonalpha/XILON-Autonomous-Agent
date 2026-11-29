"""Deterministic orchestration; configuration is not proof of connectivity."""
import os
import json
import shutil
from xilon.ai import provider_status

SERVICES={
    "telegram":("TELEGRAM_BOT_TOKEN","TELEGRAM_CHAT_ID"),
    "reddit":("XILON_REDDIT_TOKEN","XILON_REDDIT_SUBREDDIT","XILON_REDDIT_USER_AGENT"),
    "instagram":("XILON_INSTAGRAM_ACCOUNT","XILON_INSTAGRAM_TOKEN","XILON_META_API_VERSION","XILON_MEDIA_PUBLIC_ORIGIN"),
    "youtube":("XILON_YOUTUBE_CREDENTIALS",),
    "tiktok":("XILON_TIKTOK_TOKEN",),
    "github":("XILON_GITHUB_TOKEN","XILON_REPOSITORIES"),
    "gmail":("XILON_GMAIL_CREDENTIALS",),
    "play":("XILON_PLAY_CREDENTIALS","XILON_PACKAGES","XILON_PACKAGE_REPOSITORIES"),
    "ci":("XILON_GITHUB_TOKEN","XILON_WORKFLOWS"),
    "release":("XILON_ARTIFACT_DIR","XILON_UPLOAD_CERT_SHA256"),
    "facebook":("XILON_FACEBOOK_PAGE_ID","XILON_FACEBOOK_PAGE_TOKEN","XILON_META_API_VERSION"),
    "x":("X_API_KEY","X_API_SECRET","X_ACCESS_TOKEN","X_ACCESS_SECRET"),
    "linkedin":("XILON_LINKEDIN_AUTHOR","XILON_LINKEDIN_TOKEN","XILON_LINKEDIN_VERSION"),
}

def readiness():
    result={}
    for service,keys in SERVICES.items():
        missing=[k for k in keys if not os.getenv(k)]
        result[service]={"configured":not missing,"missing":missing,"connection_verified":False}
    result["youtube"]["analytics_credentials_configured"]=bool(os.getenv("XILON_YOUTUBE_ANALYTICS_CREDENTIALS"))
    confirmed=set(os.getenv("XILON_SOCIAL_NO_COST_CONFIRMED","").split(","))
    for platform in ("facebook","instagram","reddit","x","linkedin","tiktok","youtube"):
        result[platform]["no_cost_attested"]=platform in confirmed
    result["media"]={"configured":bool(os.getenv("XILON_MEDIA_DIR")),"missing_tools":[t for t in ("ffmpeg","ffprobe") if not shutil.which(t)],"connection_verified":False}
    result["release"]["missing_tools"]=[t for t in ("jarsigner","keytool") if not shutil.which(t)]
    from xilon.security_audit import audit
    from xilon.preflight import inspect
    return {"local_preflight":inspect(),"security":audit(),"services":result,"ai":provider_status(),"production_release_enabled":False,"production_draft_packages_configured":bool(os.getenv("XILON_PRODUCTION_DRAFT_PACKAGES"))}

def dashboard(store):
    tables={r[0] for r in store.db.execute("SELECT name FROM sqlite_master WHERE type='table'")}
    counts={}
    for table in ("jobs","pipelines","publication_plans","campaigns","social_schedule","retry_control","remediation_flows","media_uploads","release_handoffs","lifecycle_campaigns"):
        if table in tables:
            counts[table]={r[0]:r[1] for r in store.db.execute("SELECT state,count(*) FROM "+table+" GROUP BY state")}
    from xilon.supervisor import health
    return {"engine_health":health(store),"configuration":readiness(),"counts":counts,"incident_count":store.db.execute("SELECT count(*) FROM play_incidents").fetchone()[0] if "play_incidents" in tables else 0}

def triage(store):
    from xilon.account_guard import records,remediation_plan
    result=[]
    for incident in records(store)[:100]:
        plan=remediation_plan(store,incident["id"])
        result.append({"id":incident["id"],"packages":plan["packages"],"scope":incident["assessment"].get("scope"),
                       "tasks":plan["tasks"],"priority":incident["assessment"].get("priority"),
                       "next_command":"/play-plan "+incident["id"]})
    result.sort(key=lambda x:x["scope"]!="account")
    return {"incidents":result,"writes_performed":False}
