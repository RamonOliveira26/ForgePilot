"""Local review of immutable demo receipts. Never use browser-supplied Git arguments."""
import re
import time
from fastapi import HTTPException
from .app import home
from .ledger import read, lock
from .projects import git
from .trace import Trace
from .reports import audit, export, retrieve


def timeline(job):
    root = home()/'demos'/job
    report = read(root/'report.json')
    prior = report['source']
    rows = []
    for r in report['receipts']:
        head = r['head']
        if not re.fullmatch('[0-9a-f]{40,64}',head) or r['base']!=prior:
            raise ValueError('invalid chain')
        if git(root/'copy','show','-s','--format=%P %T',head)!=prior+' '+r['tree']:
            raise ValueError('invalid receipt')
        diff = git(root/'copy','show','--no-ext-diff','--no-textconv','--format=',head,'--','value.txt')
        rows.append(dict(stage=r['stage'],commit=head,file='value.txt',checks=r['checks'],
                         tree=r['tree'],diff=diff[:8192],truncated=len(diff)>8192))
        prior = head
    return report,rows


def review(path, owner, body):
    job = path.name
    trace = Trace(path,job)
    report,rows = timeline(job)
    with lock(path):
        if not trace.load()['versions']:
            items = [dict(id=r['stage'],criteria=['fixture'],stages=[r['stage']],
                          files={'value.txt':r['tree']},tests={'fixture':r['checks']},
                          environment='demo') for r in rows]
            rev = trace.publish(items,owner)
            for r in rows:
                proof = dict(tree=r['tree'],commit=r['commit'],environment='demo',checks={'fixture':True})
                for dim in ('implemented','tested'):
                    trace.record(job,rev,r['stage'],dim,proof)
        version = trace.load()['versions'][-1]['revision']
        if body['action']=='assess':
            if version!=body['revision']:
                raise HTTPException(409)
            row = next((r for r in rows if r['stage']==body['item']),None)
            if not row or row['commit']!=body['commit']:
                raise HTTPException(409)
            proof = dict(tree=row['tree'],commit=row['commit'],environment='demo',checks={'fixture':True})
            trace.record(job,version,row['stage'],'accepted',proof,reviewer=owner,reason=body.get('reason'))
        doc = audit(trace,report,owner)
        if body['action']=='export':
            out = export(path/'exports',doc,time.time())
            return retrieve(out,owner,time.time())
        return dict(rows=rows,matrix=trace.matrix(),revision=version,changes=doc['changes'])
