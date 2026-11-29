"""Snapshot an existing database without creating or migrating the source."""
import os
import sqlite3
import json
from pathlib import Path
from contextlib import closing
from types import SimpleNamespace
from xilon.backup import create,integrity

def snapshot(database):
    path=Path(database).resolve(strict=True)
    if not path.is_file():
        raise ValueError("Database must be an existing file")
    with closing(sqlite3.connect(path.as_uri()+"?mode=ro",uri=True,timeout=30)) as db:
        if not integrity(db)["integrity_ok"]:
            raise RuntimeError("Source database integrity failed")
        return create(SimpleNamespace(db=db))

if __name__=="__main__":
    print(json.dumps(snapshot(os.environ["XILON_DB"])))
