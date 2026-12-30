"""Recover a lost receipt only for an exact match. Never replay uncertain effects."""
from pathlib import Path
from .commit import confirm
from .ledger import read,record,lock
from .projects import git


def reconcile(root,home,key,write=False):
    if not key.replace('-','').isalnum():
        raise ValueError('invalid step')
    path=home/'staged'/(key+'.json')
    if not path.exists():
        return dict(state='review',reason='no tested tree')
    intent=read(path)
    if git(root,'rev-parse','HEAD')==intent['base']:
        return dict(state='review',reason='commit missing; preserve working tree')
    receipt=confirm(root,intent)
    saved=home/'receipts'/(key+'.json')
    if saved.exists():
        if read(saved)!=receipt:
            raise ValueError('receipt differs')
        return dict(state='complete',receipt=receipt)
    if write:
        with lock(home/'writer'):
            record(home/'receipts',key,confirm(root,intent))
    return dict(state='recovered' if write else 'recoverable',receipt=receipt)


def cli(args):
    if args[1] in ('inspect','reconcile'):
        _,action,root,home,key,*flags=args
        return reconcile(Path(root),Path(home),key,action=='reconcile' and flags==['--apply'])
    from .demo import command
    return command(args)
