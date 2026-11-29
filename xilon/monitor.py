import time
from xilon.pipeline import init, inspect

def tick(store, now=None):
    now=time.time() if now is None else now
    init(store)
    store.db.execute("CREATE TABLE IF NOT EXISTS monitor (id TEXT PRIMARY KEY, next_check REAL NOT NULL, failures INTEGER NOT NULL)")
    store.db.commit()
    rows=store.db.execute("""SELECT p.id, COALESCE(m.failures,0) AS failures
        FROM pipelines p LEFT JOIN monitor m ON p.id=m.id
        WHERE p.state IN ('waiting_ci','ci_observed')
        AND COALESCE(m.next_check,0)<=? ORDER BY COALESCE(m.next_check,0) LIMIT 5""",(now,)).fetchall()
    results=[]
    for row in rows:
        try:
            result=inspect(store,row["id"])
            failures=0
            delay=60
            if result["state"] in ("ci_passed","ci_failed"):
                results.append(result)
        except Exception:
            failures=row["failures"]+1
            delay=min(3600,60*2**min(failures,6))
        with store.db:
            store.db.execute("INSERT INTO monitor VALUES(?,?,?) ON CONFLICT(id) DO UPDATE SET next_check=excluded.next_check, failures=excluded.failures",(row["id"],now+delay,failures))
    return results
