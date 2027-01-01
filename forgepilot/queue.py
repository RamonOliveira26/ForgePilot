"""Local POSIX scheduler. Expiry fences the owner but never implies it stopped."""
import fcntl
import os
import shutil
import sqlite3
import time
from contextlib import contextmanager
from pathlib import Path

from .projects import inspect


class Queue:
    def __init__(self, directory, workers=1, cpu=None, spare=0, clock=time.time):
        self.path = Path(directory)
        self.path.mkdir(mode=0o700, parents=True, exist_ok=True)
        self.workers, self.cpu, self.spare = workers, cpu or os.cpu_count() or 1, spare
        self.clock = clock
        with self.tx() as db:
            db.executescript("""
            CREATE TABLE IF NOT EXISTS commands(key TEXT PRIMARY KEY,job TEXT,action TEXT,proof TEXT,expires REAL,priority INTEGER,status TEXT DEFAULT 'pending');
            CREATE TABLE IF NOT EXISTS jobs(
              id TEXT PRIMARY KEY, root TEXT, resource TEXT, priority INTEGER,
              cpu INTEGER, bytes INTEGER, born REAL, state TEXT DEFAULT 'queued',
              generation INTEGER DEFAULT 0, until REAL DEFAULT 0, served REAL DEFAULT 0);
            CREATE TABLE IF NOT EXISTS deps(job TEXT, parent TEXT, PRIMARY KEY(job,parent));
            """)

    @contextmanager
    def tx(self):
        db = sqlite3.connect(self.path/'scheduler.db', timeout=15)
        db.row_factory = sqlite3.Row
        try:
            with db:
                db.execute('BEGIN IMMEDIATE')
                yield db
        finally:
            db.close()

    def submit(self, job, repo, priority=0, resource='', deps=(), cpu=1, space=0, approved=True):
        root = inspect(repo)['id']
        if not job or cpu < 1 or space < 0 or not -10 <= priority <= 10:
            raise ValueError('invalid admission')
        with self.tx() as db:
            for dep in deps:
                if not db.execute('SELECT 1 FROM jobs WHERE id=?',(dep,)).fetchone():
                    raise ValueError('unknown dependency')
                db.execute('INSERT INTO deps VALUES(?,?)',(job, dep))
            db.execute('INSERT INTO jobs(id,root,resource,priority,cpu,bytes,born) VALUES(?,?,?,?,?,?,?)',
                       (job,root,resource,priority,cpu,space,self.clock()))
            if not approved:
                db.execute("UPDATE jobs SET state='ready' WHERE id=?",(job,))

    def claim(self, ttl=60, job_id=None):
        with self.tx() as db:
            now = self.clock()
            active = db.execute("SELECT * FROM jobs WHERE state='running'").fetchall()
            if len(active) >= self.workers or ttl <= 0:
                return
            free = shutil.disk_usage(self.path).free - self.spare - sum(j['bytes'] for j in active)
            cores = self.cpu - sum(j['cpu'] for j in active)
            job = db.execute("""
                SELECT * FROM jobs j WHERE state='queued' AND (? IS NULL OR id=?) AND cpu<=? AND bytes<=?
                AND NOT EXISTS (SELECT 1 FROM commands c WHERE c.job=j.id AND c.status='pending')
                AND NOT EXISTS (SELECT 1 FROM jobs a WHERE a.state='running'
                  AND (j.root=a.root OR (j.resource<>'' AND j.resource=a.resource)))
                AND NOT EXISTS (SELECT 1 FROM deps d JOIN jobs p ON p.id=d.parent
                  WHERE d.job=j.id AND p.state<>'done')
                ORDER BY priority+CAST((?-born)/60 AS INT) DESC,
                  (SELECT max(served) FROM jobs b WHERE b.root=j.root), born, rowid LIMIT 1
            """,(job_id,job_id,cores,free,now)).fetchone()
            if job:
                db.execute("""UPDATE jobs SET state='running',generation=generation+1,
                           until=?,served=? WHERE id=?""",(now+ttl,now,job['id']))
                return job['id'],job['generation']+1

    def current(self, db, lease, expired=False):
        row = db.execute("SELECT * FROM jobs WHERE id=? AND generation=? AND state='running'",lease).fetchone()
        if not row or (row['until'] <= self.clock()) != expired:
            raise PermissionError('stale lease or reconciliation required')
        return row

    def heartbeat(self, lease, ttl=60):
        with self.tx() as db:
            self.current(db,lease)
            if ttl <= 0:
                raise ValueError('ttl')
            db.execute('UPDATE jobs SET until=? WHERE id=?',(self.clock()+ttl,lease[0]))

    def effect(self, lease, repo, action, *, finish=False, recover=False):
        root = inspect(repo)['id']
        with (self.path/root).open('a') as lock:
            fcntl.flock(lock, fcntl.LOCK_EX)
            with self.tx() as db:
                row = self.current(db,lease,recover)
                if row['root'] != root or inspect(repo)['id'] != root:
                    raise PermissionError('wrong root')
                result = action()
                if recover and result not in ('done','queued','failed'):
                    raise ValueError('verify previous process and Git receipt first')
                if finish or recover:
                    db.execute('UPDATE jobs SET state=? WHERE id=?',
                               (result if recover else 'done',lease[0]))
                return result
