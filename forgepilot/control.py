"""Each request is consumed only at a safe point, outside Git writes."""
import json

TRANSITIONS = {
    'start': {'ready':'queued'},
    'pause': {'queued':'paused','running':'paused'},
    'resume': {'paused':'queued'},
    'cancel': dict.fromkeys(('paused','queued','running','ready'),'cancelled'),
    'priority': {'queued':'queued'},
}


class Control:
    def __init__(self, queue):
        self.q = queue
        with queue.tx() as db:
            db.execute("""CREATE TABLE IF NOT EXISTS commands(
                key TEXT PRIMARY KEY, job TEXT, action TEXT, proof TEXT, expires REAL,
                priority INTEGER, status TEXT DEFAULT 'pending')""")

    def request(self, key, job, action, proof, expires, priority=0, db=None):
        if db is None:
            with self.q.tx() as tx:
                return self.request(key,job,action,proof,expires,priority,tx)
        if action not in TRANSITIONS or not -10 <= priority <= 10 or not key:
            raise ValueError('invalid request')
        data = (job,action,json.dumps(proof,sort_keys=True),expires,priority)
        old = db.execute('SELECT * FROM commands WHERE key=?',(key,)).fetchone()
        if old:
            if tuple(old)[1:6] != data:
                raise ValueError('conflicting request')
            return old['status']
        if expires <= self.q.clock() or not db.execute('SELECT 1 FROM jobs WHERE id=?',(job,)).fetchone():
            raise PermissionError('invalid job or expiry')
        db.execute("INSERT INTO commands VALUES(?,?,?,?,?,?,'pending')",(key,*data))
        return 'pending'

    def consume(self, key, authorize, lease=None, stop=None):
        with self.q.tx() as db:
            cmd = db.execute('SELECT * FROM commands WHERE key=?',(key,)).fetchone()
            if cmd['status'] != 'pending':
                return cmd['status']
            job = db.execute('SELECT * FROM jobs WHERE id=?',(cmd['job'],)).fetchone()
            action = cmd['action']
            target = TRANSITIONS[action].get(job['state'])
            if job['state']=='running':
                if not lease or lease[0]!=job['id']:
                    return 'pending'
                self.q.current(db,lease)
            blocked = target=='queued' and db.execute("""SELECT 1 FROM deps d JOIN jobs j
                ON j.id=d.parent WHERE d.job=? AND j.state!='done'""",(job['id'],)).fetchone()
            if not target or blocked or cmd['expires']<=self.q.clock() or not authorize(
                    job,action,json.loads(cmd['proof'])):
                status = 'rejected'
            else:
                if action=='cancel' and lease and stop and not stop():
                    return 'pending'
                db.execute('UPDATE jobs SET state=?,priority=? WHERE id=?',
                           (target,cmd['priority'] if action=='priority' else job['priority'],job['id']))
                status = 'applied'
            db.execute('UPDATE commands SET status=? WHERE key=?',(status,key))
            return status
