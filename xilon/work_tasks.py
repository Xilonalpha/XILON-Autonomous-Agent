import json
import time
import uuid

def init(store):
    store.db.execute("CREATE TABLE IF NOT EXISTS work_tasks (id TEXT PRIMARY KEY, goal TEXT NOT NULL, state TEXT NOT NULL, history TEXT NOT NULL, updated REAL NOT NULL)")
    store.db.commit()

def checkpoint(store,key,history):
    with store.db:
        store.db.execute("UPDATE work_tasks SET history=?,updated=? WHERE id=? AND state='running'",(json.dumps(history,ensure_ascii=False),time.time(),key))

def status(store,key):
    init(store)
    row=store.db.execute("SELECT id,state,updated,history FROM work_tasks WHERE id=?",(key,)).fetchone()
    if not row:
        raise ValueError("Sarcină necunoscută")
    return {"id":row[0],"state":row[1],"updated":row[2],"history":json.loads(row[3])}

def recent(store):
    init(store)
    return [{"id":r[0],"state":r[1],"updated":r[2]} for r in store.db.execute("SELECT id,state,updated FROM work_tasks ORDER BY updated DESC LIMIT 20")]

def run_task(store,goal,runner,resume=None):
    init(store)
    if not isinstance(goal,str) or not goal.strip() or len(goal)>2000:
        raise ValueError("Obiectiv invalid")
    key=uuid.uuid4().hex
    history=[]
    if resume:
        row=store.db.execute("SELECT goal,state,history,updated FROM work_tasks WHERE id=?",(resume,)).fetchone()
        if not row or not (row[1] in ("interrupted","step_limit") or (row[1]=="running" and time.time()-row[3]>1800)):
            raise ValueError("Sarcina nu poate fi reluată")
        goal=row[0]
        history=json.loads(row[2])
        with store.db:
            claimed=store.db.execute("UPDATE work_tasks SET state=\x27resumed\x27,updated=? WHERE id=? AND state=? AND updated=?",(time.time(),resume,row[1],row[3]))
            if claimed.rowcount!=1:
                raise ValueError("Sarcina a fost deja preluată")
    with store.db:
        store.db.execute("INSERT INTO work_tasks VALUES(?,?,'running',?,?)",(key,goal,json.dumps(history),time.time()))
    try:
        result=runner(goal,history,lambda h:checkpoint(store,key,h))
        state=result["state"]
    except Exception as exc:
        state="interrupted"
        result={"state":state,"error":type(exc).__name__}
    with store.db:
        store.db.execute("UPDATE work_tasks SET state=?,updated=? WHERE id=?",(state,time.time(),key))
    return {"task_id":key,"resumed_from":resume,**result}
