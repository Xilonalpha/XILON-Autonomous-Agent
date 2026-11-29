import json
import os

def projects():
    return sorted(set(p.strip() for p in os.getenv("XILON_REPOSITORIES","").split(",") if p.strip()))

def history(store):
    store.db.execute("CREATE TABLE IF NOT EXISTS conversation (id INTEGER PRIMARY KEY, question TEXT, answer TEXT)")
    return [dict(r) for r in reversed(store.db.execute("SELECT question,answer FROM conversation ORDER BY id DESC LIMIT 6").fetchall())]

def remember(store, question, result):
    history(store)
    if set(result)=={"message"} and isinstance(result["message"],str):
        with store.db:
            store.db.execute("INSERT INTO conversation(question,answer) VALUES (?,?)",(question[:500],result["message"][:700]))
            store.db.execute("DELETE FROM conversation WHERE id NOT IN (SELECT id FROM conversation ORDER BY id DESC LIMIT 30)")

def clear(store):
    history(store)
    with store.db:
        store.db.execute("DELETE FROM conversation")

def resolve(name):
    if not isinstance(name,str):
        return None
    matches=[p for p in projects() if name.casefold() in (p.casefold(),p.split("/")[-1].casefold())]
    return matches[0] if len(matches)==1 else None
