import os
import json
import time
import requests
from xilon.marketing import get

def init(store):
    store.db.execute("""CREATE TABLE IF NOT EXISTS social_posts (
        campaign TEXT NOT NULL, platform TEXT NOT NULL, state TEXT NOT NULL,
        result TEXT NOT NULL, created REAL NOT NULL, PRIMARY KEY(campaign,platform))""")
    store.db.commit()

def send(platform,body):
    if platform=="facebook":
        import re
        page=os.environ["XILON_FACEBOOK_PAGE_ID"]
        version=os.environ["XILON_META_API_VERSION"]
        if not page.isdigit() or not re.fullmatch(r"v\d+\.\d+",version):
            raise ValueError("Configurație Meta invalidă")
        response=requests.post(f"https://graph.facebook.com/{version}/{page}/feed",
            headers={"Authorization":"Bearer "+os.environ["XILON_FACEBOOK_PAGE_TOKEN"]},
            data={"message":body},timeout=30,allow_redirects=False)
    elif platform=="x":
        from requests_oauthlib import OAuth1
        auth=OAuth1(os.environ["X_API_KEY"],os.environ["X_API_SECRET"],os.environ["X_ACCESS_TOKEN"],os.environ["X_ACCESS_SECRET"])
        response=requests.post("https://api.x.com/2/tweets",auth=auth,json={"text":body},timeout=30,allow_redirects=False)
    elif platform=="reddit":
        import re
        community=os.environ["XILON_REDDIT_SUBREDDIT"]
        if not re.fullmatch(r"[A-Za-z0-9_]{2,21}",community):
            raise ValueError("Comunitate invalidă")
        response=requests.post("https://oauth.reddit.com/api/submit",headers={"Authorization":"Bearer "+os.environ["XILON_REDDIT_TOKEN"],"User-Agent":os.environ["XILON_REDDIT_USER_AGENT"]},data={"api_type":"json","sr":community,"kind":"self","title":"App update","text":body,"sendreplies":"true"},timeout=30,allow_redirects=False)
        response.raise_for_status()
        if not 200<=response.status_code<300:
            raise RuntimeError("Răspuns Reddit neașteptat")
        data=response.json()["json"]
        if data.get("errors") or not data.get("data",{}).get("name"):
            raise RuntimeError("Reddit nu a confirmat postarea")
        return {"remote_id":data["data"]["name"]}
    elif platform=="linkedin":
        import re
        author=os.environ["XILON_LINKEDIN_AUTHOR"]
        version=os.environ["XILON_LINKEDIN_VERSION"]
        if not re.fullmatch(r"urn:li:(person|organization):[A-Za-z0-9_-]+",author) or not re.fullmatch(r"\d{6}",version):
            raise ValueError("Configurație LinkedIn invalidă")
        response=requests.post("https://api.linkedin.com/rest/posts",headers={"Authorization":"Bearer "+os.environ["XILON_LINKEDIN_TOKEN"],"LinkedIn-Version":version,"X-Restli-Protocol-Version":"2.0.0"},json={"author":author,"commentary":body,"visibility":"PUBLIC","distribution":{"feedDistribution":"MAIN_FEED","targetEntities":[],"thirdPartyDistributionChannels":[]},"lifecycleState":"PUBLISHED","isReshareDisabledByAuthor":False},timeout=30,allow_redirects=False)
        response.raise_for_status()
        identifier=response.headers.get("x-restli-id")
        if not identifier or not 200<=response.status_code<300:
            raise RuntimeError("Confirmare LinkedIn absentă")
        return {"remote_id":identifier}
    else:
        raise ValueError("Publicare directă indisponibilă")
    response.raise_for_status()
    if not 200<=response.status_code<300:
        raise RuntimeError("Răspuns neașteptat")
    data=response.json()
    identifier=data.get("id") if platform=="facebook" else data.get("data",{}).get("id")
    if not identifier:
        raise RuntimeError("Confirmare absentă")
    return {"remote_id":str(identifier)}

def publish(store,key,platform,schedule_id=None):
    if platform not in ("facebook","x","linkedin","reddit") or platform not in os.getenv("XILON_SOCIAL_ENABLED","").split(","):
        raise ValueError("Platformă neactivată")
    if platform not in os.getenv("XILON_SOCIAL_NO_COST_CONFIRMED","").split(","):
        raise ValueError("Costurile API nu sunt confirmate de titular")
    campaign=get(store,key)
    if campaign["state"]!="approved" or platform not in campaign["posts"]:
        raise ValueError("Campanie neaprobată")
    init(store)
    from xilon.scheduler import init as schedule_init
    schedule_init(store)
    with store.db:
        store.db.execute("BEGIN IMMEDIATE")
        reservation=store.db.execute("SELECT id,state FROM social_schedule WHERE campaign=? AND platform=?",(key,platform)).fetchone()
        if reservation and reservation["state"] in ("scheduled","executing","reconciliation_required"):
            if reservation["id"]!=schedule_id or reservation["state"]!="executing":
                raise ValueError("Publicare rezervată sau nereconciliată")
        if schedule_id is not None and (not reservation or reservation["id"]!=schedule_id or reservation["state"]!="executing"):
            raise ValueError("Rezervare invalidă")
        if store.db.execute("INSERT OR IGNORE INTO social_posts VALUES(?,?,'sending','{}',?)",(key,platform,time.time())).rowcount!=1:
            raise ValueError("Publicare deja încercată; verifică rezultatul")
    try:
        result=send(platform,campaign["posts"][platform])
    except Exception:
        with store.db:
            store.db.execute("UPDATE social_posts SET state='reconciliation_required' WHERE campaign=? AND platform=?",(key,platform))
        raise
    with store.db:
        store.db.execute("UPDATE social_posts SET state='published',result=? WHERE campaign=? AND platform=?",(json.dumps(result),key,platform))
    return {"campaign":key,"platform":platform,"state":"published",**result}

def status(store,key):
    init(store)
    return {"campaign":key,"posts":[dict(r) for r in store.db.execute("SELECT platform,state,result,created FROM social_posts WHERE campaign=?",(key,))]}
