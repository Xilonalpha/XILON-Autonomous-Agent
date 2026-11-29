"""Consistent local SQLite snapshots, without automatic restoration."""
import os
import sqlite3
import tempfile
import uuid
from pathlib import Path
from contextlib import closing

def integrity(db):
    rows=db.execute("PRAGMA quick_check").fetchall()
    return {"integrity_ok":len(rows)==1 and rows[0][0]=="ok"}

def create(store):
    configured=os.getenv("XILON_BACKUP_DIR")
    if not configured:
        raise ValueError("Director backup neconfigurat")
    root=Path(configured).resolve()
    root.mkdir(mode=0o700,parents=True,exist_ok=True)
    if root.stat().st_mode & 0o077:
        raise ValueError("Permisiuni backup prea largi")
    if store.db.in_transaction:
        raise ValueError("Tranzacție activă")
    fd,temp=tempfile.mkstemp(prefix=".snapshot-",dir=root)
    os.close(fd)
    name="snapshot-"+uuid.uuid4().hex+".sqlite"
    target=root/name
    try:
        with closing(sqlite3.connect(temp)) as destination:
            store.db.backup(destination)
            destination.execute("PRAGMA journal_mode=DELETE")
            if not integrity(destination)["integrity_ok"]:
                raise RuntimeError("Backup invalid")
        with open(temp,"rb") as stream:
            os.fsync(stream.fileno())
        os.link(temp,target)
        directory=os.open(root,os.O_RDONLY|os.O_DIRECTORY)
        try:
            os.fsync(directory)
        finally:
            os.close(directory)
        return {"filename":name,"bytes":target.stat().st_size,"integrity_ok":True,"restored":False}
    finally:
        os.unlink(temp)
