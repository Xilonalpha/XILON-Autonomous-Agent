"""Execute only approved, due campaigns; never retry uncertain external writes."""
import os
import time
import json
from xilon.work_campaign import init
from xilon.work_social import publish

def tick(store):
    if os.getenv("XILON_WORK_AUTO_PUBLISH")!="1":
        return []
    allowed=set(os.getenv("XILON_WORK_AUTO_PUBLISH_PACKAGES","").split(","))-{""}
    platforms=set(os.getenv("XILON_WORK_AUTO_PUBLISH_PLATFORMS","").split(","))&{"facebook","x","reddit"}
    if not allowed or not platforms:
        return []
    init(store)
    rows=store.db.execute("SELECT id,payload,due FROM work_campaigns WHERE state='ready' AND due<=? ORDER BY due",(time.time(),)).fetchall()
    for key,raw,due in rows:
        p=json.loads(raw)
        if p.get("package") not in allowed or p.get("platform") not in platforms:
            continue
        if time.time()-due>86400:
            with store.db:
                changed=store.db.execute("UPDATE work_campaigns SET state='expired' WHERE id=? AND state='ready'",(key,)).rowcount
            return [{"id":key,"state":"expired","published":False}] if changed else []
        try:
            return [publish(store,key)]
        except Exception as exc:
            with store.db:
                store.db.execute("UPDATE work_campaigns SET state='reconciliation_required' WHERE id=? AND state IN ('ready','publishing')",(key,))
            row=store.db.execute("SELECT state FROM work_campaigns WHERE id=?",(key,)).fetchone()
            return [{"id":key,"state":row[0] if row else "unknown","published":None,"error":type(exc).__name__}]
    return []
