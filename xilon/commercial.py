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
    raise ValueError("Analytics indisponibil pentru platformă")

def collect(store,key):
    init(store)
    results=[]
    for post in status(store,key)["posts"]:
        if post["state"]!="published":
            continue
        platform=post["platform"]
        try:
            identifier=json.loads(post["result"])["remote_id"]
            metrics=observe(platform,identifier)
            timestamp=time.time()
            item={"platform":platform,"remote_id":identifier,"observed":timestamp,"metrics":metrics,"source":"authorized_platform_api"}
            with store.db:
                store.db.execute("INSERT INTO commercial_observations VALUES(?,?,?,?,?)",(key,platform,identifier,timestamp,json.dumps(item)))
            results.append(item)
        except Exception as exc:
            results.append({"platform":platform,"error":type(exc).__name__})
    return {"campaign":key,"observations":results,"installs":None,"revenue":None,"attribution_verified":False}

def history(store,key):
    init(store)
    return {"campaign":key,"observations":[json.loads(r[0]) for r in store.db.execute("SELECT payload FROM commercial_observations WHERE campaign=? ORDER BY observed DESC LIMIT 50",(key,))],"installs":None,"revenue":None}
