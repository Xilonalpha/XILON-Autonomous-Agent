"""Explicit read-only probes; no publication or AI generation."""
import os
import re
import requests

def probe():
    results={}
    def run(name,configured,callback):
        if not configured:
            results[name]={"state":"not_configured"}
            return
        try:
            callback()
            results[name]={"state":"read_verified","write_permissions_verified":False}
        except Exception as exc:
            results[name]={"state":"failed","error":type(exc).__name__}
    def telegram():
        token=os.environ["TELEGRAM_BOT_TOKEN"]
        if not re.fullmatch(r"[0-9]+:[A-Za-z0-9_-]+",token):
            raise ValueError("Invalid token format")
        response=requests.get("https://api.telegram.org/bot"+token+"/getMe",timeout=15,allow_redirects=False)
        if response.status_code!=200 or response.json().get("ok") is not True:
            raise RuntimeError("Telegram probe failed")
    def github():
        response=requests.get("https://api.github.com/user",headers={"Authorization":"Bearer "+os.environ["XILON_GITHUB_TOKEN"],"Accept":"application/vnd.github+json"},timeout=15,allow_redirects=False)
        if response.status_code!=200 or not response.json().get("login"):
            raise RuntimeError("GitHub probe failed")
    def gmail():
        import json
        from google.oauth2.credentials import Credentials
        from googleapiclient.discovery import build
        credentials=Credentials.from_authorized_user_info(json.loads(os.environ["XILON_GMAIL_CREDENTIALS"]),["https://www.googleapis.com/auth/gmail.readonly"])
        build("gmail","v1",credentials=credentials,cache_discovery=False).users().getProfile(userId="me").execute()
    run("telegram",os.getenv("TELEGRAM_BOT_TOKEN"),telegram)
    run("github",os.getenv("XILON_GITHUB_TOKEN"),github)
    run("gmail",os.getenv("XILON_GMAIL_CREDENTIALS"),gmail)
    return {"services":results,"publication_performed":False,"scope":"identity/read access only"}
