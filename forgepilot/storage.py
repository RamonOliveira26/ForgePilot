"""Local SQLite store. BEGIN IMMEDIATE serializes event allocation per database."""
import json
import sqlite3
from .ledger import utc

SCHEMA = """
CREATE TABLE IF NOT EXISTS owner(id TEXT PRIMARY KEY);
CREATE TABLE IF NOT EXISTS project(id TEXT PRIMARY KEY, owner TEXT NOT NULL REFERENCES owner);
CREATE TABLE IF NOT EXISTS plan(id TEXT PRIMARY KEY, project TEXT REFERENCES project, body TEXT NOT NULL);
CREATE TRIGGER IF NOT EXISTS frozen BEFORE UPDATE ON plan BEGIN SELECT RAISE(ABORT,'immutable'); END;
CREATE TABLE IF NOT EXISTS stage(id TEXT PRIMARY KEY, plan TEXT REFERENCES plan);
CREATE TABLE IF NOT EXISTS dependency(stage TEXT REFERENCES stage, parent TEXT REFERENCES stage, PRIMARY KEY(stage,parent));
CREATE TABLE IF NOT EXISTS run(id TEXT PRIMARY KEY, owner TEXT NOT NULL REFERENCES owner, state TEXT NOT NULL DEFAULT 'queued', version INTEGER DEFAULT 0);
CREATE TABLE IF NOT EXISTS attempt(id TEXT PRIMARY KEY, run TEXT REFERENCES run, stage TEXT REFERENCES stage);
CREATE TABLE IF NOT EXISTS event(owner TEXT, key TEXT, run TEXT REFERENCES run, seq INTEGER, state TEXT, created TEXT, PRIMARY KEY(owner,key), UNIQUE(run,seq));
CREATE TABLE IF NOT EXISTS outbox(run TEXT, seq INTEGER, sent INTEGER DEFAULT 0, PRIMARY KEY(run,seq), FOREIGN KEY(run,seq) REFERENCES event(run,seq));
CREATE TABLE IF NOT EXISTS evidence(id TEXT PRIMARY KEY, attempt TEXT REFERENCES attempt, digest TEXT);
CREATE TABLE IF NOT EXISTS receipt(id TEXT PRIMARY KEY, body TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS usage(run TEXT REFERENCES run, stage TEXT, attempt TEXT, event TEXT, tokens INTEGER CHECK(tokens>=0), PRIMARY KEY(run,stage,attempt,event));
PRAGMA user_version=2;
"""
NEXT = {'queued':{'running','cancelled'}, 'running':{'checking','failed','paused'},
        'paused':{'running'}, 'checking':{'committing','failed','running'},
        'committing':{'completed','failed'}}


def connect(path):
    db = sqlite3.connect(path, timeout=3)
    db.execute('PRAGMA foreign_keys=ON')
    db.execute('PRAGMA journal_mode=WAL')
    if db.execute('PRAGMA user_version').fetchone()[0] > 2:
        raise ValueError('newer database')
    db.executescript('BEGIN IMMEDIATE;'+SCHEMA+'COMMIT;')
    return db


def transition(db, owner, run, expected, state, key):
    with db:
        db.execute('BEGIN IMMEDIATE')
        old = db.execute('SELECT run,seq,state FROM event WHERE owner=? AND key=?',(owner,key)).fetchone()
        seq = expected+1
        if old:
            if old != (run,seq,state):
                raise ValueError('conflicting event')
            return seq
        row = db.execute('SELECT state,version FROM run WHERE owner=? AND id=?',(owner,run)).fetchone()
        if not row or row[1] != expected or state not in NEXT.get(row[0],set()):
            raise ValueError('stale or invalid transition')
        db.execute('UPDATE run SET state=?,version=? WHERE id=?',(state,seq,run))
        db.execute('INSERT INTO event VALUES(?,?,?,?,?,?)',(owner,key,run,seq,state,utc()))
        db.execute('INSERT INTO outbox(run,seq) VALUES(?,?)',(run,seq))
        return seq


def import_receipt(db,key,data):
    with db:
        body = json.dumps(data,sort_keys=True)
        db.execute('INSERT OR IGNORE INTO receipt VALUES(?,?)',(key,body))
        if db.execute('SELECT body FROM receipt WHERE id=?',(key,)).fetchone()[0]!=body:
            raise ValueError('receipt changed')
