import os
import json
import sqlite3
import time
import requests

PROVIDERS = {
    "cerebras": ("https://api.cerebras.ai/v1/chat/completions", ""),
    "openrouter": ("https://openrouter.ai/api/v1/chat/completions", ""),
    "groq": ("https://api.groq.com/openai/v1/chat/completions", "openai/gpt-oss-20b"),
    "mistral": ("https://api.mistral.ai/v1/chat/completions", "mistral-small-latest"),
}

def eligible():
    # Explicit attestation: provider account must have a hard free-only limit.
    free = set(os.getenv("XILON_FREE_PROVIDERS", "groq").split(","))
    order = dict.fromkeys(os.getenv("XILON_PROVIDER_ORDER", "groq,mistral").split(","))
    for name in order:
        if name not in PROVIDERS or name not in free:
            continue
        if name == "mistral" and os.getenv("XILON_MISTRAL_ENABLED") != "1":
            continue
        if name in ("cerebras","openrouter"):
            model=os.getenv("XILON_"+name.upper()+"_MODEL","")
            if not model or os.getenv("XILON_"+name.upper()+"_ENABLED")!="1":
                continue
            if name=="openrouter" and not model.endswith(":free"):
                continue
        if os.getenv(name.upper()+"_API_KEY"):
            yield name

def connect():
    db = sqlite3.connect(os.getenv("XILON_DB","xilon.sqlite"),timeout=15)
    db.execute("CREATE TABLE IF NOT EXISTS ai_usage(provider TEXT, ts INTEGER, tokens INTEGER)")
    db.execute("CREATE TABLE IF NOT EXISTS ai_cooldown(provider TEXT PRIMARY KEY, until_ts INTEGER, reason TEXT)")
    return db

def reserve(provider, estimate, now, *, receipt=False):
    from contextlib import closing
    with closing(connect()) as db, db:
        db.execute("BEGIN IMMEDIATE")
        row = db.execute("SELECT until_ts FROM ai_cooldown WHERE provider=?", (provider,)).fetchone()
        if row and row[0]>now:
            return False
        db.execute("DELETE FROM ai_usage WHERE ts<?",(now-86400,))
        count,tokens=db.execute("SELECT count(*),coalesce(sum(tokens),0) FROM ai_usage WHERE provider=?",(provider,)).fetchone()
        minute=db.execute("SELECT count(*) FROM ai_usage WHERE provider=? AND ts>?",(provider,now-60)).fetchone()[0]
        prefix="XILON_"+provider.upper()+"_"
        if count>=int(os.getenv(prefix+"DAILY_REQUESTS","100")) or minute>=int(os.getenv(prefix+"RPM","5")) or tokens+estimate>int(os.getenv(prefix+"DAILY_TOKENS","50000")):
            return False
        cursor=db.execute("INSERT INTO ai_usage VALUES(?,?,?)",(provider,now,estimate))
        return cursor.lastrowid if receipt else True

def settle(provider, receipt, timestamp, estimate, usage):
    """Keep the conservative reservation unless usage is explicitly reported."""
    if not isinstance(usage,dict):
        return False
    total=usage.get("total_tokens")
    if type(total) is not int or total<=0:
        return False
    from contextlib import closing
    with closing(connect()) as db, db:
        cursor=db.execute("UPDATE ai_usage SET tokens=? WHERE rowid=? AND provider=? AND ts=? AND tokens=?",(total,receipt,provider,timestamp,estimate))
        return cursor.rowcount==1

def error_reason(response):
    # Never persist arbitrary provider messages, which may echo source or secrets.
    try:
        error=response.json().get("error",{})
        code=error.get("code")
    except (ValueError,AttributeError,TypeError):
        code=None
    known={"json_validate_failed","invalid_request_error","context_length_exceeded","model_not_found","rate_limit_exceeded","invalid_api_key","insufficient_quota","unsupported_value"}
    return "http_"+str(response.status_code)+(":"+code if isinstance(code,str) and code in known else "")

def cooldown(provider, seconds, reason):
    from contextlib import closing
    with closing(connect()) as db, db:
        db.execute("INSERT INTO ai_cooldown VALUES(?,?,?) ON CONFLICT(provider) DO UPDATE SET until_ts=excluded.until_ts,reason=excluded.reason",(provider,int(time.time())+seconds,reason))

class AIUnavailable(RuntimeError):
    pass

def provider_status():
    from contextlib import closing
    now = int(time.time())
    active = set(eligible())
    result = []
    with closing(connect()) as db:
        for name in PROVIDERS:
            count, tokens = db.execute("SELECT count(*),coalesce(sum(tokens),0) FROM ai_usage WHERE provider=? AND ts>=?", (name,now-86400)).fetchone()
            row = db.execute("SELECT until_ts,reason FROM ai_cooldown WHERE provider=?", (name,)).fetchone()
            prefix = "XILON_"+name.upper()+"_"
            result.append({"provider":name,"enabled":name in active,
                "requests_24h":count,"reserved_tokens_24h":tokens,
                "request_limit":int(os.getenv(prefix+"DAILY_REQUESTS","100")),
                "token_limit":int(os.getenv(prefix+"DAILY_TOKENS","50000")),
                "cooldown_seconds":max(0,row[0]-now) if row else 0,
                "last_error":row[1] if row else None})
    return {"providers":result,"paid_fallback":False,"usage_type":"reported usage when available; conservative reservations otherwise"}

def availability(provider, estimate, now):
    from contextlib import closing
    prefix="XILON_"+provider.upper()+"_"
    with closing(connect()) as db:
        row=db.execute("SELECT until_ts FROM ai_cooldown WHERE provider=?",(provider,)).fetchone()
        count,tokens=db.execute("SELECT count(*),coalesce(sum(tokens),0) FROM ai_usage WHERE provider=? AND ts>=?",(provider,now-86400)).fetchone()
        minute=db.execute("SELECT count(*) FROM ai_usage WHERE provider=? AND ts>?",(provider,now-60)).fetchone()[0]
    if row and row[0]>now:
        return "cooldown"
    if count>=int(os.getenv(prefix+"DAILY_REQUESTS","100")):
        return "daily_requests"
    if minute>=int(os.getenv(prefix+"RPM","5")):
        return "minute_requests"
    if tokens+estimate>int(os.getenv(prefix+"DAILY_TOKENS","50000")):
        return "daily_tokens"
    return "ready"

def generate(prompt, system="", task="route", image=None):
    if image is not None and (not isinstance(image,str) or len(image)>2000000 or task!="vision"):
        raise ValueError("Imagine invalidă")
    outcomes=[]
    for provider in eligible():
        url, default = PROVIDERS[provider]
        key=os.environ[provider.upper()+"_API_KEY"]
        prefix="XILON_"+provider.upper()+"_"
        model=os.getenv(prefix+task.upper()+"_MODEL",os.getenv(prefix+"MODEL",default))
        if image is not None:
            model=os.getenv(prefix+"VISION_MODEL","")
            if not model or provider not in ("groq","mistral","openrouter"):
                continue
        if provider=="openrouter" and not model.endswith(":free"):
            continue
        limit=1024 if task in ("route","vision") else 8192
        estimate=len((prompt+system).encode("utf-8"))+limit+512+(4096 if image is not None else 0)
        timestamp=int(time.time())
        receipt=reserve(provider,estimate,timestamp,receipt=True)
        if not receipt:
            outcomes.append(provider+":"+availability(provider,estimate,timestamp))
            continue
        try:
            user_content=prompt if image is None else [{"type":"text","text":prompt},{"type":"image_url","image_url":{"url":"data:image/jpeg;base64,"+image}}]
            response=requests.post(url,headers={"Authorization":"Bearer "+key},json={"model":model,"messages":[{"role":"system","content":system+" Return only a JSON object."},{"role":"user","content":user_content}],"response_format":{"type":"json_object"},"max_tokens":limit},timeout=90,allow_redirects=False)
            if not 200<=response.status_code<300:
                status=response.status_code
                delay=86400 if status==402 else 3600 if status in (401,403) else 60
                if status==429:
                    try:
                        delay=max(60,min(86400,int(response.headers.get("Retry-After","60"))))
                    except ValueError:
                        delay=60
                reason=error_reason(response)
                outcomes.append(provider+":"+reason)
                cooldown(provider,delay,reason)
                continue
            payload=response.json()
            settle(provider,receipt,timestamp,estimate,payload.get("usage"))
            data=json.loads(payload["choices"][0]["message"]["content"])
            if isinstance(data,dict):
                return data
            outcomes.append(provider+":invalid_json_object")
            cooldown(provider,60,"invalid_json_object")
        except (requests.RequestException,ValueError,KeyError,IndexError,TypeError,AttributeError):
            outcomes.append(provider+":request_or_response_error")
            cooldown(provider,60,"request_or_response_error")
    raise AIUnavailable("AI indisponibil; fără fallback plătit. "+("; ".join(outcomes) or "Niciun furnizor eligibil."))
