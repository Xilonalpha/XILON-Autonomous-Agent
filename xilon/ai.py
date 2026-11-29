import os
import json
import sqlite3
import time
import requests

def generate(prompt, system="", task="route"):
    providers = ["groq","mistral"] if task=="route" else ["mistral","groq"]
    for provider in providers:
        if provider=="mistral" and os.getenv("XILON_MISTRAL_ENABLED")!="1":
            continue
        key=os.getenv(provider.upper()+"_API_KEY")
        if not key:
            continue
        model=os.getenv("XILON_"+provider.upper()+"_MODEL", "llama-3.3-70b-versatile" if provider=="groq" else "mistral-small-latest")
        limit=1024 if task=="route" else 8192
        estimate=len((prompt+system).encode("utf-8"))+limit+512
        now=int(time.time())
        with sqlite3.connect(os.getenv("XILON_DB","xilon.sqlite"),timeout=15) as db:
            db.execute("CREATE TABLE IF NOT EXISTS ai_usage(provider TEXT, ts INTEGER, tokens INTEGER)")
            db.execute("BEGIN IMMEDIATE")
            db.execute("DELETE FROM ai_usage WHERE ts<?",(now-86400,))
            count,tokens=db.execute("SELECT count(*),coalesce(sum(tokens),0) FROM ai_usage WHERE provider=?",(provider,)).fetchone()
            minute=db.execute("SELECT count(*) FROM ai_usage WHERE provider=? AND ts>?",(provider,now-60)).fetchone()[0]
            if count>=100 or minute>=5 or tokens+estimate>50000:
                continue
            db.execute("INSERT INTO ai_usage VALUES(?,?,?)",(provider,now,estimate))
        url="https://api.groq.com/openai/v1/chat/completions" if provider=="groq" else "https://api.mistral.ai/v1/chat/completions"
        try:
            response=requests.post(url,headers={"Authorization":"Bearer "+key},json={"model":model,"messages":[{"role":"system","content":system+" Return only a JSON object."},{"role":"user","content":prompt}],"response_format":{"type":"json_object"},"max_tokens":limit},timeout=90)
            if not response.ok:
                continue
            data=json.loads(response.json()["choices"][0]["message"]["content"])
            if isinstance(data,dict):
                return data
        except (requests.RequestException,ValueError,KeyError,IndexError,TypeError):
            continue
    raise RuntimeError("AI unavailable or internal quota exhausted")
