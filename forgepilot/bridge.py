"""Host-controlled grants and replayable v1 event outbox. No network egress."""
import argparse
from uuid import uuid4
from . import editorial
import json
import re
import secrets
import time
from datetime import UTC, datetime
from fastapi import HTTPException, Request

from .auth import digest
from .panel import folder, locate
from .queue import Queue
from .ledger import atomic, read

READ = {'projects.read','runs.read','events.read'}
CONTROL = READ | {'changes.read','actions.request','actions.read','actions.decide','actions.cancel'}
AUDIENCES = {'control':CONTROL,'postpilot':READ}
REF = re.compile('[a-zA-Z0-9][a-zA-Z0-9_-]{2,63}')


def utc(t):
    return datetime.fromtimestamp(t,UTC).strftime('%Y-%m-%dT%H:%M:%SZ')


def database():
    q = Queue(folder('owner'))
    with q.tx() as db:
        db.executescript("""
        CREATE TABLE IF NOT EXISTS bindings(id TEXT PRIMARY KEY, token TEXT UNIQUE,
            audience TEXT, job TEXT, project TEXT, run TEXT, scopes TEXT, expires REAL,
            UNIQUE(audience,run));
        CREATE TABLE IF NOT EXISTS milestones(job TEXT,seq INTEGER,event TEXT UNIQUE,
            state TEXT,category TEXT,at TEXT,PRIMARY KEY(job,seq));
        CREATE TABLE IF NOT EXISTS positions(id TEXT PRIMARY KEY,binding TEXT,seq INTEGER,
            expires REAL,UNIQUE(binding,seq));
        """)
    return q


def pair(job, project, run, scopes=READ, audience='control', ttl=3600, *, alias=None, own=None):
    if audience=='postpilot':
        editorial.allow(project,run,alias,own)
        if set(scopes)!=READ:
            raise ValueError('read-only grant required')
    if not (isinstance(project,str) and isinstance(run,str) and REF.fullmatch(project) and REF.fullmatch(run) and 0<ttl<=86400
            and scopes and set(scopes)<=AUDIENCES.get(audience,set())):
        raise ValueError('invalid grant')
    path = locate('owner',job)
    if not (path/'permit.json').exists() or not read(path/'project.json')['fixture']:
        raise PermissionError('only approved demo')
    token = secrets.token_urlsafe(32)
    binding = str(uuid4())
    expires = int(time.time())+ttl
    with database().tx() as db:
        job_row = db.execute('SELECT state FROM jobs WHERE id=?',(job,)).fetchone()
        if not job_row or (audience=='postpilot' and job_row['state']!='done'):
            raise PermissionError('approved fixture required, completed for editorial use')
        db.execute('INSERT INTO bindings VALUES(?,?,?,?,?,?,?,?)',
                   (binding,digest(token),audience,job,project,run,json.dumps(sorted(scopes)),expires))
    result = dict(binding=binding,token=token,project=project,run=run,scopes=sorted(scopes),
                expires=utc(expires),port=8071)
    return editorial.profile(result,alias) if audience=='postpilot' else result


def revoke(binding):
    with database().tx() as db:
        if db.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='devices'").fetchone():
            db.execute('DELETE FROM devices WHERE binding=?',(binding,))
        db.execute('DELETE FROM bindings WHERE id=?',(binding,))
        db.execute('DELETE FROM positions WHERE binding=?',(binding,))


def authorize(db, request, scope, run=None):
    header = request.headers.get('authorization','')
    if not header.startswith('Bearer ') or request.headers.get('origin'):
        raise HTTPException(403)
    if request.headers.get('x-contract-version','1')!='1':
        raise HTTPException(400)
    row = db.execute('SELECT * FROM bindings WHERE token=? AND expires>?',
                     (digest(header[7:]),time.time())).fetchone()
    if not row or (run is not None and run!=row['run']) or scope not in AUDIENCES.get(row['audience'],set()) or scope not in json.loads(row['scopes']):
        raise HTTPException(403)
    if request.headers.get('x-audience',row['audience'])!=row['audience']:
        raise HTTPException(403)
    return row


def append(db, job, state, category, key, at, seq):
    event = 'e'+digest(job+':'+key)[:40]
    old = db.execute('SELECT * FROM milestones WHERE event=?',(event,)).fetchone()
    if old:
        if (state,category,seq)!=(old['state'],old['category'],old['seq']):
            raise ValueError('event conflict')
        return
    db.execute('INSERT INTO milestones VALUES(?,?,?,?,?,?)',(job,seq,event,state,category,utc(at)))


def sync(db, job):
    root = folder('owner').parents[1]/'demos'/job
    if (root/'report.json').exists():
        receipts = read(root/'report.json')['receipts']
        for i,r in enumerate(receipts):
            stamp = (root/'receipts'/(r['stage']+'.json')).stat().st_mtime
            append(db,job,'running','test_passed',r['stage']+'-test',stamp,2*i+1)
            append(db,job,'completed' if i==len(receipts)-1 else 'running','commit',r['stage'],stamp,2*i+2)


def cursor(db,binding,seq):
    db.execute('DELETE FROM positions WHERE expires<=?',(time.time(),))
    db.execute('INSERT OR IGNORE INTO positions VALUES(?,?,?,?)',
               ('c'+secrets.token_hex(16),binding,seq,time.time()+3600))
    return db.execute('SELECT id FROM positions WHERE binding=? AND seq=?',(binding,seq)).fetchone()[0]


def page(db,b,after,limit):
    if not 1<=limit<=100:
        raise HTTPException(400)
    seq = 0
    if after is not None:
        pos = db.execute('SELECT seq FROM positions WHERE id=? AND binding=? AND expires>?',
                         (after,b['id'],time.time())).fetchone()
        if not pos:
            raise HTTPException(410,'snapshot required')
        seq = pos[0]
    latest = db.execute('SELECT max(seq) FROM milestones WHERE job=?',(b['job'],)).fetchone()[0] or 0
    if seq<latest-1000:
        raise HTTPException(410,'snapshot required')
    rows = db.execute('SELECT * FROM milestones WHERE job=? AND seq>? ORDER BY seq LIMIT ?',
                      (b['job'],seq,limit)).fetchall()
    if any(r['seq']!=seq+i for i,r in enumerate(rows,1)):
        raise HTTPException(410,'gap')
    if b['audience']=='postpilot':
        return editorial.page(b,rows,cursor(db,b['id'],seq+len(rows)))
    items = [dict(version=1,run=b['run'],sequence=r['seq'],event_id=r['event'],
                  state=r['state'],category=r['category'],occurred_at=r['at']) for r in rows]
    return dict(version=1,events=items,cursor=cursor(db,b['id'],seq+len(rows)))


def available(b,state):
    from .control import TRANSITIONS
    if not state or "actions.request" not in json.loads(b["scopes"]):
        return []
    return [k for k,v in TRANSITIONS.items() if k!="priority" and state[0] in v]


def mount(app):
    @app.get('/v1/projects')
    def projects(request:Request):
        with database().tx() as db:
            b = authorize(db,request,'projects.read')
            if b['audience']=='postpilot':
                return editorial.projects(b)
            return dict(version=1,projects=[dict(project=b['project'],run=b['run'])])

    @app.get('/v1/runs/{run}')
    def snapshot(run:str,request:Request):
        with database().tx() as db:
            b = authorize(db,request,'runs.read',run)
            sync(db,b['job'])
            last = db.execute('SELECT * FROM milestones WHERE job=? ORDER BY seq DESC LIMIT 1',
                              (b['job'],)).fetchone()
            if b['audience']=='postpilot':
                return editorial.snapshot(b,last)
            state = db.execute('SELECT state FROM jobs WHERE id=?',(b['job'],)).fetchone()
            seq = last['seq'] if last else 0
            return dict(version=1,project=b['project'],state=state[0] if state else 'unknown',
                        expires=utc(b['expires']),sequence=seq,origin='host',actions=available(b,state),
                        evidence=last['event'] if last else None,cursor=cursor(db,b['id'],seq))

    @app.get('/v1/runs/{run}/events')
    def events(run:str,request:Request,after:str|None=None,limit:int=50):
        with database().tx() as db:
            b = authorize(db,request,'events.read',run)
            sync(db,b['job'])
            return page(db,b,after,limit)

    @app.get('/v1/runs/{run}/changes')
    def changes(run:str,request:Request):
        with database().tx() as db:
            b = authorize(db,request,'changes.read',run)
            sync(db,b['job'])
            from .inspection import timeline
            files = []
            if (folder('owner').parents[1]/'demos'/b['job']/'report.json').exists():
                for row in timeline(b['job'])[1]:
                    safe = [line for line in row['diff'].splitlines() if re.fullmatch(r'[+-]\d{1,6}',line)]
                    files.append(dict(alias='sample',diff=safe))
            return dict(version=1,files=files)


def cli(args):
    parser = argparse.ArgumentParser()
    parser.add_argument('mode',choices=('pair','revoke','status'))
    parser.add_argument('id')
    parser.add_argument('--project')
    parser.add_argument('--alias')
    parser.add_argument('--own')
    parser.add_argument('--device')
    parser.add_argument('--run')
    parser.add_argument('--audience',choices=AUDIENCES,default='control')
    a = parser.parse_args(args[1:])
    if a.mode=='pair':
        from .actions import enroll, SCOPES
        profile = pair(a.id,a.project,a.run,READ | SCOPES if a.device else READ,audience=a.audience,alias=a.alias,own=a.own)
        if a.device:
            secret = enroll(profile['binding'],a.device)
            atomic(folder('owner')/'devices'/(profile['binding']+'.json'),dict(device=a.device,secret=secret))
        atomic(folder('owner')/'private'/(profile['binding']+'.json'),profile)
        return {'binding':profile['binding'],'profile_directory':str(folder('owner')/'private')}
    if a.mode=='revoke':
        revoke(a.id)
    with database().tx() as db:
        return {'active':bool(db.execute('SELECT 1 FROM bindings WHERE id=? AND expires>?',
                                          (a.id,time.time())).fetchone())}
