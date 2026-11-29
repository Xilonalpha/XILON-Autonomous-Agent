import time
import uuid
import json
from datetime import datetime
from xilon.marketing import get
from xilon.social import publish

def init(store):
    store.db.execute("""CREATE TABLE IF NOT EXISTS social_schedule (
        id TEXT PRIMARY KEY,campaign TEXT NOT NULL,platform TEXT NOT NULL,
        due REAL NOT NULL,state TEXT NOT NULL,result TEXT NOT NULL,
        UNIQUE(campaign,platform))""")
    store.db.commit()

def parse_due(value):
    dt=datetime.fromisoformat(value.replace("Z","+00:00"))
    if dt.tzinfo is None:
        raise ValueError("Fus orar obligatoriu")
    return dt.timestamp()

def schedule(store,key,platform,when):
    import os
    campaign=get(store,key)
    if campaign["state"]!="approved" or platform not in campaign["posts"] or platform not in ("x","facebook","linkedin","reddit"):
        raise ValueError("Campanie sau platformă neautorizată")
    if platform not in os.getenv("XILON_SOCIAL_ENABLED","").split(",") or platform not in os.getenv("XILON_SOCIAL_NO_COST_CONFIRMED","").split(","):
        raise ValueError("Platformă neactivată pentru cost zero")
    due=parse_due(when)
    if not time.time()<due<=time.time()+30*86400:
        raise ValueError("Data trebuie să fie în următoarele 30 zile")
    init(store)
    from xilon.social import init as posts_init
    posts_init(store)
    identifier=uuid.uuid4().hex
    with store.db:
        store.db.execute("BEGIN IMMEDIATE")
        if store.db.execute("SELECT 1 FROM social_posts WHERE campaign=? AND platform=?",(key,platform)).fetchone():
            raise ValueError("Publicare deja încercată")
        store.db.execute("INSERT INTO social_schedule VALUES(?,?,?,?,'scheduled','{}')",(identifier,key,platform,due))
    return {"id":identifier,"state":"scheduled","due":when}

def cancel(store,key):
    init(store)
    with store.db:
        if store.db.execute("UPDATE social_schedule SET state='cancelled' WHERE id=? AND state='scheduled'",(key,)).rowcount!=1:
            raise ValueError("Sarcina nu poate fi anulată")
    return {"id":key,"state":"cancelled"}

def listing(store):
    init(store)
    return {"scheduled":[dict(r) for r in store.db.execute("SELECT * FROM social_schedule ORDER BY due DESC LIMIT 50")]}

def tick(store):
    init(store)
    rows=store.db.execute("SELECT * FROM social_schedule WHERE state='scheduled' AND due<=? ORDER BY due LIMIT 2",(time.time(),)).fetchall()
    results=[]
    for row in rows:
        with store.db:
            if store.db.execute("UPDATE social_schedule SET state='executing' WHERE id=? AND state='scheduled'",(row["id"],)).rowcount!=1:
                continue
        try:
            if time.time()-row["due"]>86400:
                raise ValueError("Sarcină expirată")
            result=publish(store,row["campaign"],row["platform"],schedule_id=row["id"])
            state="done"
        except Exception as exc:
            result={"error":type(exc).__name__}
            state="reconciliation_required"
        with store.db:
            store.db.execute("UPDATE social_schedule SET state=?,result=? WHERE id=?",(state,json.dumps(result),row["id"]))
        results.append({"id":row["id"],"state":state,"result":result})
    return results
