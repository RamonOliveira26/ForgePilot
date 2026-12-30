"""One outstanding attempt per operation. A lost response requires reconciliation."""
from .ledger import atomic, read, lock
from .plans import digest


def reserve(home, operation, failure=None, effort='high', hard_limit=None):
    if effort!='high' or hard_limit is not None:
        raise PermissionError('incompatible effort or unavailable cost telemetry')
    with lock(home):
        path=home/(digest(operation)+'.json')
        state=read(path) if path.exists() else dict(count=0,pending=False,done=False)
        if state['pending'] or state['done'] or state['count']>=2:
            raise PermissionError('reconciliation or review required')
        if state['count'] and (not failure or failure!=state.get('failure')):
            raise PermissionError('missing failure evidence')
        state.update(count=state['count']+1,pending=True)
        atomic(path,state)
        return state['count']


def finish(home,operation,attempt,failure=None):
    with lock(home):
        path=home/(digest(operation)+'.json')
        state=read(path)
        if not state['pending'] or attempt!=state['count']:
            raise ValueError('stale attempt')
        state.update(pending=False,done=failure is None,failure=failure)
        atomic(path,state)
