"""Correlate screenshot text with immutable Android source snapshots."""
import json
import re
import time
from xilon.developer import Developer

def init(store):
    store.db.execute("""CREATE TABLE IF NOT EXISTS visual_reports (
        incident TEXT NOT NULL,sha256 TEXT NOT NULL,payload TEXT NOT NULL,created REAL NOT NULL,
        PRIMARY KEY(incident,sha256))""")
    store.db.commit()

def save(store,report):
    init(store)
    with store.db:
        store.db.execute("INSERT OR REPLACE INTO visual_reports VALUES(?,?,?,?)",
            (report["incident"],report["sha256"],json.dumps(report,ensure_ascii=False),time.time()))

def correlate(store,incident,package,discovery):
    init(store)
    source=discovery(store,incident,package)
    rows=store.db.execute("SELECT payload FROM visual_reports WHERE incident=? ORDER BY created DESC LIMIT 5",(incident,)).fetchall()
    terms=set()
    for row in rows:
        report=json.loads(row[0])
        for value in report["observations_unverified"]["visible_text"]:
            value=" ".join(value.split()).casefold()
            if 4<=len(value)<=120:
                terms.add(value)
    terms=sorted(terms)[:60]
    dev=Developer(source["repository"])
    matches=[]
    errors=0
    for candidate in source["candidates"]:
        try:
            item=dev.read(candidate["path"],source["head"])
            if item["sha"]!=candidate["blob_sha"]:
                raise ValueError("Blob changed")
            for number,line in enumerate(item["content"].splitlines(),1):
                found=[term for term in terms if term in line.casefold()]
                if found and len(matches)<100:
                    matches.append({"path":item["path"],"blob_sha":item["sha"],"line":number,"matched_text":found})
        except Exception:
            errors+=1
    return {"incident":incident,"package":package,"repository":source["repository"],"head":source["head"],
            "matches":matches,"reports_considered":len(rows),"partial":source["partial"] or bool(errors) or len(matches)>=100,
            "state":"literal_text_correlation","policy_verified":False,"release_authorized":False}
