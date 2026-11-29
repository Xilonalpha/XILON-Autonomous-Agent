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
    def social_get(url,token,params=None,headers=None):
        response=requests.get(url,headers={"Authorization":"Bearer "+token,**(headers or {})},params=params,timeout=15,allow_redirects=False)
        if response.status_code!=200:
            raise RuntimeError("Read probe failed")
        return response.json()
    def meta(platform):
        version=os.environ["XILON_META_API_VERSION"]
        identifier=os.environ["XILON_FACEBOOK_PAGE_ID" if platform=="facebook" else "XILON_INSTAGRAM_ACCOUNT"]
        if not re.fullmatch(r"v\d+\.\d+",version) or not re.fullmatch(r"[0-9]+",identifier):
            raise ValueError("Invalid Meta configuration")
        token=os.environ["XILON_FACEBOOK_PAGE_TOKEN" if platform=="facebook" else "XILON_INSTAGRAM_TOKEN"]
        data=social_get("https://graph.facebook.com/"+version+"/"+identifier,token,{"fields":"id"})
        if str(data.get("id"))!=identifier:
            raise RuntimeError("Account mismatch")
    def reddit():
        data=social_get("https://oauth.reddit.com/api/v1/me",os.environ["XILON_REDDIT_TOKEN"],headers={"User-Agent":os.environ["XILON_REDDIT_USER_AGENT"]})
        if not data.get("name"):
            raise RuntimeError("Identity absent")
    def tiktok():
        data=social_get("https://open.tiktokapis.com/v2/user/info/",os.environ["XILON_TIKTOK_TOKEN"],{"fields":"open_id"})
        if data.get("error",{}).get("code")!="ok" or not data.get("data",{}).get("user",{}).get("open_id"):
            raise RuntimeError("Identity absent")
    def youtube():
        import json
        from google.oauth2.credentials import Credentials
        from googleapiclient.discovery import build
        creds=Credentials.from_authorized_user_info(json.loads(os.environ["XILON_YOUTUBE_ANALYTICS_CREDENTIALS"]),["https://www.googleapis.com/auth/youtube.readonly"])
        data=build("youtube","v3",credentials=creds,cache_discovery=False).channels().list(part="id",mine=True).execute(num_retries=0)
        if not data.get("items"):
            raise RuntimeError("Channel absent")
    def x_identity():
        from requests_oauthlib import OAuth1
        auth=OAuth1(*(os.environ[k] for k in ("X_API_KEY","X_API_SECRET","X_ACCESS_TOKEN","X_ACCESS_SECRET")))
        response=requests.get("https://api.x.com/2/users/me",auth=auth,timeout=15,allow_redirects=False)
        if response.status_code!=200 or not response.json().get("data",{}).get("id"):
            raise RuntimeError("Identity absent")
    def linkedin():
        data=social_get("https://api.linkedin.com/v2/userinfo",os.environ["XILON_LINKEDIN_TOKEN"])
        if not data.get("sub"):
            raise RuntimeError("Identity absent")
    def play():
        from xilon.release import service
        package=next(p for p in os.environ["XILON_PACKAGES"].split(",") if p)
        service(package).monetization().subscriptions().list(packageName=package,pageSize=1).execute(num_retries=0)
    run("play",os.getenv("XILON_PLAY_CREDENTIALS") and os.getenv("XILON_PACKAGES"),play)
    for platform,keys,callback in (
        ("x",("X_API_KEY","X_API_SECRET","X_ACCESS_TOKEN","X_ACCESS_SECRET"),x_identity),
        ("linkedin",("XILON_LINKEDIN_TOKEN",),linkedin),
        ("facebook",("XILON_FACEBOOK_PAGE_TOKEN","XILON_FACEBOOK_PAGE_ID","XILON_META_API_VERSION"),lambda:meta("facebook")),
        ("instagram",("XILON_INSTAGRAM_TOKEN","XILON_INSTAGRAM_ACCOUNT","XILON_META_API_VERSION"),lambda:meta("instagram")),
        ("reddit",("XILON_REDDIT_TOKEN","XILON_REDDIT_USER_AGENT"),reddit),
        ("tiktok",("XILON_TIKTOK_TOKEN",),tiktok),
        ("youtube",("XILON_YOUTUBE_ANALYTICS_CREDENTIALS",),youtube),
    ):
        configured=all(os.getenv(k) for k in keys)
        if configured and platform not in os.getenv("XILON_SOCIAL_NO_COST_CONFIRMED","").split(","):
            results[platform]={"state":"cost_not_confirmed"}
        else:
            run(platform,configured,callback)
    return {"services":results,"publication_performed":False,"scope":"identity/read access only"}
