"""Local console. Imported documents are inert. Only the built-in fixture can run."""
import secrets
import time
from pathlib import Path

from fastapi import HTTPException, Request
from fastapi.responses import HTMLResponse
from . import demo, projects, plans, planner
from .app import home
from .ledger import atomic, read, lock
from .queue import Queue
from .control import Control
from .efficiency import Window


def session(app, request, write=False):
    if write and request.headers.get('origin')!='http://127.0.0.1:8071':
        raise HTTPException(403)
    return app.state.sessions.require(request.cookies.get('fp',''),'local','panel',
                                      'write' if write else 'read',request.headers.get('x-csrf'),write)


def folder(owner):
    return home()/'console'/plans.digest(owner)


def locate(owner, job):
    if len(job)!=24 or any(c not in '0123456789abcdef' for c in job):
        raise HTTPException(404)
    path = folder(owner)/job
    if not (path/'project.json').exists():
        raise HTTPException(404)
    return path


def validate(path):
    meta = read(path/'project.json')
    repo = projects.inspect(meta['root'])
    if repo['id']!=meta['id'] or repo['dirty']:
        raise ValueError('changed checkout')
    plan = plans.inspect(path/'plan.md')
    roots = {meta['target']:repo['head']}
    return planner.preview(plan,roots,{'fixture':meta['fixture'],'attempts':2})


def summary(path):
    meta = read(path/'project.json')
    job = path.name
    state = 'registered'
    q = Queue(path.parent)
    with q.tx() as db:
        row = db.execute('SELECT state FROM jobs WHERE id=?',(job,)).fetchone()
        if row:
            state = row[0]
    result = dict(job=job,label=meta['label'],fixture=meta['fixture'],state=state)
    for name in ('view','permit'):
        if (path/(name+'.json')).exists():
            result[name] = read(path/(name+'.json'))
    run = home()/'demos'/job
    if (run/'status.json').exists():
        result.update(read(run/'status.json'))
    if (run/'report.json').exists():
        doc = read(run/'report.json')
        rows = doc['measurements']
        stats = Window(job,result['view']['approval'],'fixture','high','demo',0,1,tuple(rows)).summary(job)
        result.update(stats=stats,seconds=round(sum(x['elapsed'] for x in rows),3),
                      selection=[{k:x[k] for k in ('stage','bytes','reference','removed')} for x in rows],
                      last=doc['receipts'][-1]['head'][:12])
    return result


def operate(owner, body):
    base = folder(owner)
    action = body['action']
    if action=='list':
        return [summary(p.parent) for p in base.glob('*/project.json')]
    if action=='register':
        job = secrets.token_hex(12)
        path = base/job
        path.mkdir(parents=True,mode=0o700)
        fixture = not body.get('root')
        repo = path/'sample' if fixture else Path(body['root'])
        if fixture:
            demo.init(repo)
        meta = projects.inspect(repo)
        meta.update(label='Demonstração' if fixture else repo.name,fixture=fixture,
                    target='Demo' if fixture else body['target'])
        atomic(path/'project.json',meta)
        return summary(path)
    path = locate(owner,body['job'])
    job = path.name
    if action in ("review","assess","export"):
        from .inspection import review
        return review(path,owner,body)
    with lock(path):
        meta = read(path/'project.json')
        q = Queue(base)
        if action=='import':
            if (path/'permit.json').exists():
                raise ValueError('approved plan frozen')
            source = body.get('source') or (demo.guide() if meta['fixture'] else '')
            if len(source.encode())>4000000:
                raise ValueError('size')
            candidate = path/'pending.md'
            candidate.write_text(source,encoding='utf8')
            plans.inspect(candidate)
            old = read(path/'view.json') if (path/'view.json').exists() else {}
            candidate.replace(path/'plan.md')
            (path/'view.json').unlink(missing_ok=True)
            view = validate(path)
            view['previous'] = old.get('approval')
            view['added'] = sorted(set(view['order'])-set(old.get('order',[])))
            view['removed'] = sorted(set(old.get('order',[]))-set(view['order']))
            atomic(path/'view.json',view)
        elif action in ('approve','start'):
            view = validate(path)
            if body['approval']!=view['approval']:
                raise PermissionError('review changed')
            if action=='approve':
                permit = planner.approve(view,body['approval'],time.time())
                if not (path/'permit.json').exists():
                    atomic(path/'permit.json',permit)
                    if meta['fixture'] and (path/'plan.md').read_text()==demo.guide():
                        q.submit(job,meta['root'],approved=False)
            else:
                if not meta['fixture'] or (path/'plan.md').read_text()!=demo.guide():
                    raise PermissionError('only built-in demo')
                permit = read(path/'permit.json')
                planner.require(view,permit,time.time())
                ctrl = Control(q)
                ctrl.request(job,job,'start',permit,permit['expires'])
                if ctrl.consume(job,lambda j,a,p:p==permit)!='applied':
                    raise PermissionError('blocked')
                lease = q.claim(120,job)
                if lease:
                    from .actions import execute
                    execute(q,lease,meta['root'])
        else:
            raise ValueError('action')
        return summary(path)


def mount(app):
    @app.get('/',response_class=HTMLResponse)
    def index():
        from .screen import HTML
        return HTML

    @app.post('/console')
    def console(request:Request,body:dict):
        grant = session(app,request,body.get('action') not in ('list','review'))
        try:
            return operate(grant.owner,body)
        except (ValueError,OSError,KeyError,PermissionError,TypeError):
            raise HTTPException(409,'Revise o plano, o vínculo e a base Git.')
