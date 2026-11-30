import json
import time
import uuid
from xilon.ai import AIUnavailable
from xilon.work_tasks import init, checkpoint

def setup(store):
    init(store)
    store.db.execute("CREATE TABLE IF NOT EXISTS work_queue (id TEXT PRIMARY KEY, attempts INTEGER NOT NULL, due REAL NOT NULL, result TEXT, delivered INTEGER NOT NULL DEFAULT 0)")
    store.db.commit()

def enqueue(store,goal):
    setup(store)
    if not isinstance(goal,str) or not goal.strip() or len(goal)>2000:
        raise ValueError("Obiectiv invalid")
    key=uuid.uuid4().hex
    with store.db:
        store.db.execute("INSERT INTO work_tasks VALUES(?,?,'queued','[]',?)",(key,goal,time.time()))
        store.db.execute("INSERT INTO work_queue VALUES(?,0,?,NULL,0)",(key,time.time()))
    return {"task_id":key,"state":"queued"}

def recover(store):
    # Called only after exclusive worker lock acquisition.
    setup(store)
    with store.db:
        store.db.execute("UPDATE work_tasks SET state='interrupted' WHERE state='running' AND id IN (SELECT id FROM work_queue)")
        store.db.execute("UPDATE work_queue SET result=? WHERE result IS NULL AND id IN (SELECT id FROM work_tasks WHERE state='interrupted')",(json.dumps({"state":"interrupted","reason":"worker_restart_requires_review"}),))

def tick(store,runner,deliver):
    setup(store)
    for key,raw in store.db.execute("SELECT id,result FROM work_queue WHERE result IS NOT NULL AND delivered=0 LIMIT 10").fetchall():
        deliver(key,json.loads(raw))
        with store.db:
            store.db.execute("UPDATE work_queue SET delivered=1 WHERE id=?",(key,))
    row=store.db.execute("SELECT t.id,t.goal,t.history,q.attempts FROM work_tasks t JOIN work_queue q ON t.id=q.id WHERE t.state='queued' AND q.due<=? ORDER BY q.due LIMIT 1",(time.time(),)).fetchone()
    if not row:
        return
    key,goal,raw,attempts=row
    with store.db:
        claimed=store.db.execute("UPDATE work_tasks SET state='running',updated=? WHERE id=? AND state='queued'",(time.time(),key))
        if claimed.rowcount!=1:
            return
        store.db.execute("UPDATE work_queue SET attempts=attempts+1 WHERE id=?",(key,))
    try:
        result=runner(goal,json.loads(raw),lambda h:checkpoint(store,key,h))
    except AIUnavailable:
        result={"state":"ai_unavailable"}
    except Exception as exc:
        result={"state":"interrupted","error":type(exc).__name__}
    state=result.get("state","interrupted")
    retry=state in ("step_limit","ai_unavailable") and attempts<2
    with store.db:
        store.db.execute("UPDATE work_tasks SET state=?,updated=? WHERE id=?",("queued" if retry else state,time.time(),key))
        store.db.execute("UPDATE work_queue SET due=?,result=? WHERE id=?",(time.time()+120*(attempts+1),None if retry else json.dumps(result,ensure_ascii=False),key))
