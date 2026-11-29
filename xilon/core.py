import sqlite3
import json
import uuid
import time
from datetime import datetime, timezone

class Store:
    def __init__(self, path):
        self.db = sqlite3.connect(path, timeout=15)
        self.db.execute('PRAGMA journal_mode=WAL')
        self.db.execute('PRAGMA busy_timeout=15000')
        self.db.execute('PRAGMA synchronous=FULL')
        self.db.row_factory = sqlite3.Row
        self.db.execute("CREATE TABLE IF NOT EXISTS jobs (id TEXT PRIMARY KEY, command TEXT NOT NULL, state TEXT NOT NULL, result TEXT, created TEXT NOT NULL, source TEXT UNIQUE)")
        self.db.execute("CREATE TABLE IF NOT EXISTS deferred_jobs (id TEXT PRIMARY KEY, due REAL NOT NULL, attempts INTEGER NOT NULL)")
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
            self.db.execute("UPDATE jobs SET state='queued' WHERE state='deferred' AND id IN (SELECT id FROM deferred_jobs WHERE due<=?)", (time.time(),))
            return self.db.execute("UPDATE jobs SET state='running' WHERE id=(SELECT id FROM jobs WHERE state='queued' ORDER BY rowid LIMIT 1) RETURNING *").fetchone()

    def finish(self, job_id, result, failed=False):
        with self.db:
            self.db.execute("UPDATE jobs SET state=?, result=? WHERE id=? AND state='running'", ("failed" if failed else "done", json.dumps(result, ensure_ascii=False), job_id))

    def defer(self, job_id):
        with self.db:
            current=self.db.execute("SELECT state FROM jobs WHERE id=?",(job_id,)).fetchone()
            if not current or current[0]!="running":
                return False
            row = self.db.execute("SELECT attempts FROM deferred_jobs WHERE id=?", (job_id,)).fetchone()
            attempts = (row[0] if row else 0) + 1
            if attempts > 8:
                self.db.execute("UPDATE jobs SET state='failed', result=? WHERE id=? AND state='running'", (json.dumps({"message":"Limita de reîncercări AI a fost atinsă."}),job_id))
                return False
            due = time.time() + min(21600,300*2**(attempts-1))
            self.db.execute("INSERT INTO deferred_jobs VALUES(?,?,?) ON CONFLICT(id) DO UPDATE SET due=excluded.due, attempts=excluded.attempts",(job_id,due,attempts))
            self.db.execute("UPDATE jobs SET state='deferred' WHERE id=? AND state='running'",(job_id,))
            return True

    def recover(self):
        with self.db:
            self.db.execute("UPDATE jobs SET state='interrupted' WHERE state='running'")

    def status(self):
        return [dict(r) for r in self.db.execute("SELECT id,state,created FROM jobs ORDER BY rowid DESC LIMIT 20")]
