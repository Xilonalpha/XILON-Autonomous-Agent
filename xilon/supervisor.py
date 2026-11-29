"""Persistent failure isolation for independent worker cycles."""
import time

def init(store):
    with store.db:
        store.db.execute("CREATE TABLE IF NOT EXISTS engine_health (name TEXT PRIMARY KEY, failures INTEGER NOT NULL, due REAL NOT NULL, last_success REAL, last_error TEXT)")

def run(store,name,callback):
    init(store)
    now=time.time()
    row=store.db.execute("SELECT * FROM engine_health WHERE name=?",(name,)).fetchone()
    if row and row["due"]>now:
        return False
    try:
        callback()
    except Exception as exc:
        failures=(row["failures"] if row else 0)+1
        with store.db:
            store.db.execute("INSERT INTO engine_health VALUES(?,?,?,?,?) ON CONFLICT(name) DO UPDATE SET failures=excluded.failures,due=excluded.due,last_error=excluded.last_error",(name,failures,time.time()+min(900,5*2**min(failures,8)),None,type(exc).__name__))
        return False
    with store.db:
        store.db.execute("INSERT INTO engine_health VALUES(?,0,0,?,NULL) ON CONFLICT(name) DO UPDATE SET failures=0,due=0,last_success=excluded.last_success,last_error=NULL",(name,time.time()))
    return True

def health(store):
    init(store)
    now=time.time()
    engines=[]
    for row in store.db.execute("SELECT * FROM engine_health ORDER BY name"):
        item=dict(row)
        item["retry_in_seconds"]=max(0,int(item["due"]-now+0.999999))
        item["state"]="backoff" if item["due"]>now else ("retry_due" if item["failures"] else "last_cycle_ok")
        engines.append(item)
    return {"engines":engines,"external_connectivity_verified":False}
