"""Single-use decisions. The device proof key is distinct from the API token."""
import hmac
import json
import secrets
import time

from fastapi import BackgroundTasks, HTTPException, Request
from . import bridge, demo, planner
from .control import Control, TRANSITIONS
from .ledger import read
from .panel import locate, validate

SCOPES = {'actions.request','actions.read','actions.decide','actions.cancel'}


def setup(db):
    db.execute('CREATE TABLE IF NOT EXISTS devices(binding TEXT PRIMARY KEY, device TEXT, secret TEXT)')
    db.execute('''CREATE TABLE IF NOT EXISTS decisions(binding TEXT, id TEXT, body TEXT,
                  status TEXT, receipt TEXT, PRIMARY KEY(binding,id))''')


def enroll(binding, device):
    if not bridge.REF.fullmatch(device):
        raise ValueError('device')
    secret = secrets.token_hex(32)
    with bridge.database().tx() as db:
        setup(db)
        if not db.execute("SELECT 1 FROM bindings WHERE id=? AND audience='control' AND expires>?",
                          (binding,time.time())).fetchone():
            raise PermissionError('unregistered')
        db.execute('INSERT INTO devices VALUES(?,?,?)',(binding,device,secret))
    return secret


def sign(secret, challenge, accept, authenticated):
    body = json.dumps([challenge,accept,authenticated],sort_keys=True,separators=(',',':'))
    return hmac.digest(bytes.fromhex(secret),body.encode(),'sha256').hex()


def context(db, b):
    path = locate('owner',b['job'])
    permit = read(path/'permit.json')
    view = validate(path)
    planner.require(view,permit,time.time())
    if (path/'plan.md').read_text()!=demo.guide():
        raise PermissionError('unsupported plan')
    job = db.execute('SELECT state,generation FROM jobs WHERE id=?',(b['job'],)).fetchone()
    return dict(plan=view['approval'],state=job['state'],generation=job['generation'])


def get(db,b,key):
    setup(db)
    row = db.execute('SELECT * FROM decisions WHERE binding=? AND id=?',(b['id'],key)).fetchone()
    if not row:
        return None
    status = row['status']
    if status=='queued':
        status = db.execute('SELECT status FROM commands WHERE key=?',(row['receipt'],)).fetchone()[0]
    return dict(challenge=json.loads(row['body']),status=status,receipt=row['receipt'])


def consume(key, lease=None):
    q = bridge.database()
    def check(job,action,proof):
        import sqlite3
        with sqlite3.connect(q.path/'scheduler.db') as other:
            other.row_factory = sqlite3.Row
            b = other.execute('SELECT * FROM bindings WHERE id=? AND expires>?',
                              (proof['binding'],time.time())).fetchone()
            if not b or b['job']!=job['id'] or 'actions.decide' not in json.loads(b['scopes']):
                return False
            try:
                return context(other,b)==proof['context'] and action==proof['action']
            except (ValueError,OSError,PermissionError):
                return False
    return Control(q).consume(key,check,lease)


def mount(app):
    @app.post('/v1/requests')
    def create(body:dict,request:Request):
        with bridge.database().tx() as db:
            b = bridge.authorize(db,request,'actions.request')
            if set(body)!={'version','request_id','origin','run','action','device'} or body['version']!=1:
                raise HTTPException(400)
            key,action,origin = body['request_id'],body['action'],body['origin']
            if (not isinstance(key,str) or not bridge.REF.fullmatch(key) or b['run']!=body['run']
                    or origin not in ('android','lifecore') or action not in ('start','pause','resume','cancel')
                    or origin=='lifecore' and action not in ('pause','resume')):
                raise HTTPException(403)
            old = get(db,b,key)
            if old:
                if not all(old['challenge'][k]==v for k,v in body.items()):
                    raise HTTPException(409)
                return old
            dev = db.execute('SELECT device FROM devices WHERE binding=?',(b['id'],)).fetchone()
            if not dev or dev[0]!=body['device']:
                raise HTTPException(403)
            try:
                ctx = context(db,b)
            except (PermissionError,ValueError,OSError):
                raise HTTPException(409)
            if ctx['state'] not in TRANSITIONS[action]:
                raise HTTPException(409)
            challenge = dict(body,binding=b['id'],context=ctx,nonce=secrets.token_hex(24),
                             expires=min(int(time.time())+90,b['expires']))
            db.execute("INSERT INTO decisions VALUES(?,?,?,'waiting',NULL)",
                       (b['id'],key,json.dumps(challenge)))
            return get(db,b,key)

    @app.get('/v1/requests/{key}')
    def query(key:str,request:Request):
        with bridge.database().tx() as db:
            result = get(db,bridge.authorize(db,request,'actions.read'),key)
            if not result:
                raise HTTPException(404)
            return result

    @app.post('/v1/requests/{key}/cancel')
    def cancel(key:str,request:Request):
        with bridge.database().tx() as db:
            b = bridge.authorize(db,request,'actions.cancel')
            old = get(db,b,key)
            if not old:
                raise HTTPException(404)
            db.execute("UPDATE decisions SET status='cancelled' WHERE binding=? AND id=? AND status='waiting'",
                       (b['id'],key))
            return get(db,b,key)

    @app.post('/v1/requests/{key}/decision')
    def decide(key:str,body:dict,request:Request,tasks:BackgroundTasks):
        q = bridge.database()
        ctrl = Control(q)
        with q.tx() as db:
            b = bridge.authorize(db,request,'actions.decide')
            old = get(db,b,key)
            if not old:
                raise HTTPException(404)
            c = old['challenge']
            dev = db.execute('SELECT * FROM devices WHERE binding=?',(b['id'],)).fetchone()
            stamp = body.get('authenticated')
            accept = body.get('accept')
            if (set(body)!={'accept','authenticated','proof','device'} or type(accept)!=bool
                    or type(stamp)!=int or not dev or dev['device']!=body['device']
                    or not secrets.compare_digest(sign(dev['secret'],c,accept,stamp),str(body.get('proof')))):
                raise HTTPException(403)
            if old['status']!='waiting':
                return old
            if not 0<=time.time()-stamp<=60 or time.time()>=c['expires']:
                raise HTTPException(409)
            try:
                if context(db,b)!=c['context']:
                    raise HTTPException(409)
            except (PermissionError,ValueError,OSError):
                raise HTTPException(409)
            receipt = secrets.token_hex(24)
            if accept:
                ctrl.request(receipt,b['job'],c['action'],c,c['expires'],db=db)
                tasks.add_task(dispatch,receipt)
            db.execute('UPDATE decisions SET receipt=?,status=? WHERE binding=? AND id=?',
                       (receipt,'queued' if accept else 'rejected',b['id'],key))
            return get(db,b,key)


def execute(q, lease, repo):
    """Consume stops between stages. Finish an in-flight Git commit before stopping."""
    job = lease[0]
    def gate(write=None):
        if write:
            return q.effect(lease,repo,write)
        with q.tx() as db:
            pending = db.execute("""SELECT key FROM commands WHERE job=? AND status='pending'
                                  ORDER BY rowid""",(job,)).fetchall()
        for row in pending:
            if consume(row['key'],lease)=='applied':
                raise InterruptedError('stop acknowledged')
        q.heartbeat(lease,120)
    try:
        demo.run_demo(job,True,gate=gate)
        q.effect(lease,repo,lambda:None,finish=True)
    except InterruptedError:
        return
    finally:
        with q.tx() as db:
            pending = db.execute("SELECT key FROM commands WHERE job=? AND status='pending'",(job,)).fetchall()
        for row in pending:
            consume(row['key'])


def dispatch(key):
    if consume(key)!='applied':
        return
    q = bridge.database()
    with q.tx() as db:
        row = db.execute('SELECT job,action FROM commands WHERE key=?',(key,)).fetchone()
    if row['action'] in ('start','resume'):
        job = row['job']
        path = locate('owner',job)
        lease = q.claim(120,job)
        if lease:
            execute(q,lease,read(path/'project.json')['root'])
