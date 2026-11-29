"""Recover persisted terminal job results into the durable Telegram outbox."""
import json

def init(store):
    with store.db:
        store.db.execute("CREATE TABLE IF NOT EXISTS job_delivery (id TEXT PRIMARY KEY)")

def reconcile(store,owner,queue_result):
    init(store)
    rows=store.db.execute("SELECT id,state,result FROM jobs WHERE source IS NOT NULL AND state IN ('done','failed','interrupted') AND id NOT IN (SELECT id FROM job_delivery) ORDER BY rowid LIMIT 20").fetchall()
    for row in rows:
        result=json.loads(row["result"]) if row["result"] else {"state":row["state"],"message":"Sarcina a fost întreruptă; verifică starea înainte de reluare."}
        queue_result(store,owner,"job:"+row["id"],result)
        with store.db:
            store.db.execute("INSERT OR IGNORE INTO job_delivery VALUES(?)",(row["id"],))
