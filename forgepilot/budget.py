"""Atomic admission, integer units only. Missing observations never release funds."""
from datetime import datetime, timezone


class Budget:
    def __init__(self, queue):
        self.q = queue
        with queue.tx() as db:
            db.execute("""CREATE TABLE IF NOT EXISTS reservations(
                attempt TEXT PRIMARY KEY, project TEXT, run TEXT, day TEXT,
                worker TEXT, held INTEGER, actual INTEGER, started REAL, deadline REAL,
                currency TEXT, source TEXT, valid_until REAL, closed REAL)""")

    def reserve(self, project, run, attempt, worker, *, caps, deadline, units=None,
                currency=None, source=None, valid_until=None):
        with self.q.tx() as db:
            now = self.q.clock()
            day = datetime.fromtimestamp(now,timezone.utc).date().isoformat()
            if deadline <= now or not all((project,run,attempt,worker)):
                raise PermissionError('expired or incomplete')
            monetary = any(k in caps for k in ('project','day','run'))
            if monetary and not (type(units) is int and units>0 and currency and source
                                 and valid_until and valid_until>=deadline):
                raise PermissionError('price unavailable')
            rows = db.execute('SELECT * FROM reservations WHERE project=?',(project,)).fetchall()
            active = [r for r in rows if r['closed'] is None]
            history = [r for r in rows if r['run']==run]
            if len(active)>=caps['workers'] or any(r['worker']==worker for r in active):
                raise PermissionError('parallel limit')
            if len(history)>=caps['attempts'] or any(r['actual'] is None for r in history):
                raise PermissionError('attempt limit or uncertain retry')
            if sum(r['closed']-r['started'] for r in history)+deadline-now>caps['seconds']:
                raise PermissionError('time limit')
            for key,value in (('project',project),('day',day),('run',run)):
                if key not in caps:
                    continue
                group = [r for r in rows if r[key]==value]
                if any(r['currency']!=currency or not r['source'] for r in group):
                    raise PermissionError('incompatible observations')
                if sum(r['held'] if r['actual'] is None else r['actual'] for r in group)+units>caps[key]:
                    raise PermissionError(key+' limit')
            db.execute('INSERT INTO reservations VALUES(?,?,?,?,?,?,NULL,?,?,?,?,?,NULL)',
                       (attempt,project,run,day,worker,units,now,deadline,currency,source,valid_until))

    def settle(self, attempt, actual=None):
        if actual is not None and (type(actual) is not int or actual<0):
            raise ValueError('invalid measurement')
        with self.q.tx() as db:
            r = db.execute('SELECT * FROM reservations WHERE attempt=?',(attempt,)).fetchone()
            if not r or (r['actual'] is not None and r['actual']!=actual):
                raise ValueError('conflicting observation')
            db.execute('UPDATE reservations SET actual=?,closed=coalesce(closed,?) WHERE attempt=?',
                       (actual,self.q.clock(),attempt))

    def summary(self, project):
        with self.q.tx() as db:
            return [dict(r) for r in db.execute("""SELECT currency,sum(actual) known,
                sum(actual IS NULL) missing,sum(CASE WHEN actual IS NULL THEN held END) pending
                FROM reservations WHERE project=? GROUP BY currency""",(project,))]


def retry_at(reason, now, expires, failures=0, *, opt_in=False, verified=False, certain=False):
    if not (opt_in and verified and certain) or reason not in ('renewed','network','transient'):
        return None
    when = now if reason=='renewed' else now+min(300,2**min(9,max(0,failures)))
    return when if when<expires else None
