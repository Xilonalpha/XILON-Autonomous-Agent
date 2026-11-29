import time
import json

def init(store):
    store.db.execute("""CREATE TABLE IF NOT EXISTS outbox (
        id TEXT PRIMARY KEY, payload TEXT NOT NULL, delivered INTEGER DEFAULT 0,
        attempts INTEGER DEFAULT 0, next_try REAL DEFAULT 0)""")
    store.db.commit()

def enqueue(store, key, payload):
    init(store)
    with store.db:
        store.db.execute("INSERT OR IGNORE INTO outbox(id,payload) VALUES(?,?)",(key,json.dumps(payload,ensure_ascii=False)))

def flush(store, send, now=None):
    init(store)
    now=time.time() if now is None else now
    rows=store.db.execute("SELECT * FROM outbox WHERE delivered=0 AND next_try<=? ORDER BY rowid LIMIT 10",(now,)).fetchall()
    for row in rows:
        try:
            send(**json.loads(row["payload"]))
        except Exception:
            with store.db:
                store.db.execute("UPDATE outbox SET attempts=attempts+1,next_try=? WHERE id=?",(now+min(3600,30*2**min(row["attempts"],7)),row["id"]))
        else:
            with store.db:
                store.db.execute("UPDATE outbox SET delivered=1 WHERE id=?",(row["id"],))
