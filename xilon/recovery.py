"""Never replay ambiguous external writes after a restart."""
import json

RULES={
    "work_repair_plans":("starting",),
    "release_handoffs":("preparing","validating","submitting_draft"),
    "work_listings":("executing",),
    "lifecycle_campaigns":("preparing",),
    "media_uploads":("executing",),
    "remediation_flows":("launching","downloading","validating"),
    "publication_plans":("executing",),
    "social_schedule":("executing",),
    "social_posts":("sending",),
    "listing_changes":("executing",),
    "retry_control":("applying",),
    "pipelines":("applying","dispatching","retry_applying"),
}

def recover(store):
    tables={r[0] for r in store.db.execute("SELECT name FROM sqlite_master WHERE type='table'")}
    counts={}
    with store.db:
        for table,states in RULES.items():
            if table not in tables:
                continue
            placeholders=",".join("?" for _ in states)
            count=store.db.execute("UPDATE "+table+" SET state='reconciliation_required' WHERE state IN ("+placeholders+")",states).rowcount
            if count:
                counts[table]=count
    return counts

def report(store):
    tables={r[0] for r in store.db.execute("SELECT name FROM sqlite_master WHERE type='table'")}
    result={}
    for table in RULES:
        if table not in tables:
            continue
        columns={"social_posts":"campaign,platform,state","release_handoffs":"remediation,plan,state","lifecycle_campaigns":"release_id,campaign,state"}.get(table,"id,state")
        result[table]=[dict(r) for r in store.db.execute("SELECT "+columns+" FROM "+table+" WHERE state IN ('reconciliation_required','manual_reconciliation','ai_limit_reached','limit_reached') LIMIT 50")]
    return result
