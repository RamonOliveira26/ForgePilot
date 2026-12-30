"""Small, disposable summaries, separate from immutable evidence."""
import json
import time
from .ledger import read, atomic, lock
from .plans import digest
from .app import home


def location(project):
    return home()/'memory'/(digest(project)+'.json')


def remember(project, revision, receipt, next_step, ttl=86400):
    proof={k:receipt[k] for k in ('stage','tree','head','checks')}
    item=dict(proof=proof,next=next_step,revision=digest(revision),expires=time.time()+ttl)
    if len(json.dumps(item).encode())>1050:
        raise ValueError('summary too large')
    path=location(project)
    with lock(path.parent):
        atomic(path,dict(item=item,checksum=digest(item)))


def recall(project,revision,head):
    p=location(project)
    if not p.exists():
        return None
    data=read(p)
    item=data['item']
    if (data['checksum']==digest(item) and item['expires']>time.time()
            and item['revision']==digest(revision) and item['proof']['head']==head):
        return item
    return None


def cli(args):
    if args[1]=='forget':
        path=location(args[2])
        with lock(path.parent):
            path.unlink(missing_ok=True)
        return dict(forgotten=True)
    if args[1]=='inspect':
        return recall(*args[2:])
    raise ValueError("inspect or forget")
