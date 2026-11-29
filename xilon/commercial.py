"""Read-only, timestamped observations from authorized social APIs."""
import os
import json
import re
import time
import requests
from xilon.social import status

def init(store):
    store.db.execute("""CREATE TABLE IF NOT EXISTS commercial_observations (
        campaign TEXT,platform TEXT,remote_id TEXT,observed REAL,payload TEXT,
        PRIMARY KEY(campaign,platform,remote_id,observed))""")
    store.db.commit()

def fetch(url,**kwargs):
    response=requests.get(url,timeout=30,allow_redirects=False,**kwargs)
    if not 200<=response.status_code<300:
        raise RuntimeError("Analytics HTTP "+str(response.status_code))
    return response.json()

def counts(data,fields):
    return {k:data[k] for k in fields if type(data.get(k)) is int and data[k]>=0}

def observe(platform,identifier):
    if platform not in os.getenv("XILON_ANALYTICS_ENABLED","").split(",") or platform not in os.getenv("XILON_SOCIAL_NO_COST_CONFIRMED","").split(","):
        raise ValueError("Analytics neautorizat")
    if platform=="x":
        if not re.fullmatch(r"\d+",identifier):
            raise ValueError("ID invalid")
        from requests_oauthlib import OAuth1
        auth=OAuth1(os.environ["X_API_KEY"],os.environ["X_API_SECRET"],os.environ["X_ACCESS_TOKEN"],os.environ["X_ACCESS_SECRET"])
        data=fetch("https://api.x.com/2/tweets/"+identifier,auth=auth,params={"tweet.fields":"public_metrics"})["data"]
        if str(data["id"])!=identifier:
            raise ValueError("ID diferit")
        return counts(data["public_metrics"],("like_count","reply_count","retweet_count","quote_count","bookmark_count","impression_count"))
    if platform=="facebook":
        version=os.environ["XILON_META_API_VERSION"]
        if not re.fullmatch(r"v\d+\.\d+",version) or not re.fullmatch(r"\d+(?:_\d+)?",identifier):
            raise ValueError("ID sau versiune invalidă")
        data=fetch(f"https://graph.facebook.com/{version}/{identifier}",headers={"Authorization":"Bearer "+os.environ["XILON_FACEBOOK_PAGE_TOKEN"]},params={"fields":"id,shares,comments.summary(true).limit(0),reactions.summary(true).limit(0)"})
        if data.get("id")!=identifier:
            raise ValueError("ID diferit")
        return counts({"shares":data.get("shares",{}).get("count"),"comments":data.get("comments",{}).get("summary",{}).get("total_count"),"reactions":data.get("reactions",{}).get("summary",{}).get("total_count")},("shares","comments","reactions"))
    if platform=="reddit":
        if not re.fullmatch(r"t3_[a-z0-9]+",identifier):
            raise ValueError("ID invalid")
        data=fetch("https://oauth.reddit.com/api/info",headers={"Authorization":"Bearer "+os.environ["XILON_REDDIT_TOKEN"],"User-Agent":os.environ["XILON_REDDIT_USER_AGENT"]},params={"id":identifier})
        item=next(x["data"] for x in data["data"]["children"] if x["data"]["name"]==identifier)
        result=counts(item,("num_comments",))
        if type(item.get("score")) is int:
            result["score"]=item["score"]
        return result
    if platform=="instagram":
        version=os.environ["XILON_META_API_VERSION"]
        if not re.fullmatch(r"v\d+\.\d+",version) or not identifier.isdigit():
            raise ValueError("ID invalid")
        data=fetch(f"https://graph.facebook.com/{version}/{identifier}",headers={"Authorization":"Bearer "+os.environ["XILON_INSTAGRAM_TOKEN"]},params={"fields":"id,like_count,comments_count"})
        if data.get("id")!=identifier:
            raise ValueError("ID diferit")
        return counts(data,("like_count","comments_count"))
    if platform=="youtube":
        if not re.fullmatch(r"[A-Za-z0-9_-]{11}",identifier):
            raise ValueError("ID invalid")
        from google.oauth2.credentials import Credentials
        from googleapiclient.discovery import build
        creds=Credentials.from_authorized_user_info(json.loads(os.environ["XILON_YOUTUBE_ANALYTICS_CREDENTIALS"]),scopes=["https://www.googleapis.com/auth/youtube.readonly"])
        data=build("youtube","v3",credentials=creds,cache_discovery=False).videos().list(part="statistics",id=identifier).execute(num_retries=0)
        item=next(x for x in data["items"] if x["id"]==identifier)
        return {k:int(v) for k,v in item["statistics"].items() if k in ("viewCount","likeCount","commentCount") and isinstance(v,str) and v.isdigit()}
    if platform=="linkedin":
        from urllib.parse import quote
        version=os.environ["XILON_LINKEDIN_VERSION"]
        if not re.fullmatch(r"\d{6}",version) or not re.fullmatch(r"urn:li:(share|ugcPost):\d+",identifier):
            raise ValueError("ID invalid")
        data=fetch("https://api.linkedin.com/rest/socialActions/"+quote(identifier,safe=""),headers={"Authorization":"Bearer "+os.environ["XILON_LINKEDIN_TOKEN"],"LinkedIn-Version":version,"X-Restli-Protocol-Version":"2.0.0"})
        return counts({"likes":data.get("likesSummary",{}).get("totalLikes"),"comments":data.get("commentsSummary",{}).get("totalFirstLevelComments")},("likes","comments"))
    if platform=="tiktok":
        if not re.fullmatch(r"\d{1,30}",identifier):
            raise ValueError("ID video invalid")
        response=requests.post("https://open.tiktokapis.com/v2/video/query/",headers={"Authorization":"Bearer "+os.environ["XILON_TIKTOK_TOKEN"]},params={"fields":"id,view_count,like_count,comment_count,share_count"},json={"filters":{"video_ids":[identifier]}},timeout=30,allow_redirects=False)
        if not 200<=response.status_code<300:
            raise RuntimeError("TikTok analytics indisponibil")
        data=response.json()
        if data.get("error",{}).get("code")!="ok":
            raise RuntimeError("TikTok analytics neconfirmat")
        video=next(v for v in data["data"]["videos"] if str(v["id"])==identifier)
        return counts(video,("view_count","like_count","comment_count","share_count"))
    raise ValueError("Analytics indisponibil pentru platformă")

def collect(store,key):
    init(store)
    results=[]
    posts=status(store,key)["posts"]
    from xilon.media_publish import init as media_init
    media_init(store)
    for row in store.db.execute("SELECT id,platform,state,payload FROM media_uploads WHERE campaign=?",(key,)):
        payload=json.loads(row["payload"])
        if row["platform"]=="tiktok" and row["state"]=="inbox_uploaded":
            try:
                from xilon.tiktok_status import inspect
                remote=inspect(store,row["id"])
                if remote["publication_verified"]:
                    for identifier in dict.fromkeys(str(v) for v in remote["public_video_ids"] if re.fullmatch(r"\d{1,30}",str(v))):
                        posts.append({"platform":"tiktok","state":"published","result":json.dumps({"remote_id":identifier})})
            except Exception as exc:
                results.append({"platform":"tiktok","error":type(exc).__name__})
        identifier=payload.get("published_id") if row["platform"]=="instagram" and row["state"]=="published" else payload.get("remote_id") if row["platform"]=="youtube" and row["state"]=="private_uploaded" else None
        if identifier:
            posts.append({"platform":row["platform"],"state":"published","result":json.dumps({"remote_id":identifier}),"visibility":"private" if row["platform"]=="youtube" else "public"})
    for post in posts:
        if post["state"]!="published":
            continue
        platform=post["platform"]
        try:
            identifier=json.loads(post["result"])["remote_id"]
            metrics=observe(platform,identifier)
            timestamp=time.time()
            item={"platform":platform,"remote_id":identifier,"observed":timestamp,"metrics":metrics,"source":"authorized_platform_api","visibility":post.get("visibility","public")}
            with store.db:
                store.db.execute("INSERT INTO commercial_observations VALUES(?,?,?,?,?)",(key,platform,identifier,timestamp,json.dumps(item)))
            results.append(item)
        except Exception as exc:
            results.append({"platform":platform,"error":type(exc).__name__})
    return {"campaign":key,"observations":results,"installs":None,"revenue":None,"attribution_verified":False}

def history(store,key):
    init(store)
    return {"campaign":key,"observations":[json.loads(r[0]) for r in store.db.execute("SELECT payload FROM commercial_observations WHERE campaign=? ORDER BY observed DESC LIMIT 50",(key,))],"installs":None,"revenue":None}
