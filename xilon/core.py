import sqlite3
import json
import uuid
from datetime import datetime, timezone

class Store:
    def __init__(self, path):
        self.db = sqlite3.connect(path, timeout=15)
        self.db.execute('PRAGMA journal_mode=WAL')
        self.db.execute('PRAGMA busy_timeout=15000')
        self.db.row_factory = sqlite3.Row
        self.db.execute("CREATE TABLE IF NOT EXISTS jobs (id TEXT PRIMARY KEY, command TEXT NOT NULL, state TEXT NOT NULL, result TEXT, created TEXT NOT NULL, source TEXT UNIQUE)")
        self.db.commit()

    def enqueue(self, command, source=None):
        if not command.strip() or len(command) > 4000:
            raise ValueError("Comandă invalidă")
        job_id = uuid.uuid4().hex
        with self.db:
            self.db.execute("INSERT OR IGNORE INTO jobs VALUES (?, ?, 'queued', NULL, ?, ?)", (job_id, command, datetime.now(timezone.utc).isoformat(), source))
            if source is not None:
                return self.db.execute("SELECT id FROM jobs WHERE source=?", (source,)).fetchone()[0]
            return job_id

    def claim(self):
        with self.db:
            return self.db.execute("UPDATE jobs SET state='running' WHERE id=(SELECT id FROM jobs WHERE state='queued' ORDER BY rowid LIMIT 1) RETURNING *").fetchone()

    def finish(self, job_id, result, failed=False):
        with self.db:
            self.db.execute("UPDATE jobs SET state=?, result=? WHERE id=? AND state='running'", ("failed" if failed else "done", json.dumps(result, ensure_ascii=False), job_id))

    def recover(self):
        with self.db:
            self.db.execute("UPDATE jobs SET state='interrupted' WHERE state='running'")

    def status(self):
        return [dict(r) for r in self.db.execute("SELECT id,state,created FROM jobs ORDER BY rowid DESC LIMIT 20")]
