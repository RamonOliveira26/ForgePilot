import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from concurrent.futures import ThreadPoolExecutor
from forgepilot.demo import init
from forgepilot.queue import Queue


class Scheduling(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.home = p = Path(tmp.name)
        self.a, self.b = p/'a', p/'b'
        init(self.a)
        init(self.b)
        (p/'alias').symlink_to(self.a)
        self.now = 1
        self.q = Queue(p/'state',2,2,clock=lambda:self.now)

    def test_fence(self):
        q = self.q
        q.submit('a',self.a)
        q.submit('alias',self.home/'alias',-1)
        q.submit('b',self.b)
        with ThreadPoolExecutor(2) as pool:
            self.assertEqual(set(pool.map(q.claim,[10,10])),{('a',1),('b',1)})
        self.now = 12
        self.assertIsNone(q.claim())
        with self.assertRaises(PermissionError):
            q.effect(('a',1),self.a,lambda:self.fail())
        q.effect(('a',1),self.a,lambda:'done',recover=True)
        self.assertEqual(q.claim(),('alias',1))

    def test_resource(self):
        q = self.q
        q.submit('slow',self.a,-1,'port:1')
        self.now += 1500
        q.submit('fast',self.b,10,'port:1')
        q.submit('third',self.b,deps=['fast'])
        lease = q.claim()
        self.assertEqual(lease[0],'slow')
        q.heartbeat(lease)
        self.assertIsNone(q.claim())
        q.effect(lease,self.a,lambda:None,finish=True)
        self.assertEqual(q.claim()[0],'fast')

    def test_control(self):
        from forgepilot.control import Control
        q = self.q
        c = Control(q)
        valid = lambda job,action,proof: proof=='approved-head'
        q.submit('a',self.a,approved=False)
        for key,action in [('1','start'),('2','pause'),('3','resume'),('4','cancel')]:
            send = lambda: c.request(key,'a',action,'approved-head',30)
            self.assertEqual(send(),'pending')
            self.assertEqual(send(),'pending')
            lease = None
            if action in ('pause','cancel'):
                lease = self.lease
                self.assertEqual(c.consume(key,valid),'pending')
            if action=='cancel':
                self.assertEqual(c.consume(key,valid,lease,lambda:False),'pending')
            self.assertEqual(Control(q).consume(key,valid,lease,lambda:True),'applied')
            self.assertEqual(send(),'applied')
            self.lease = q.claim()
            if action=='pause':
                self.assertIsNone(self.lease)
                c.request('x','a','resume','old',30)
                self.assertEqual(c.consume('x',valid),'rejected')
        self.assertIsNone(q.claim())

    def test_budget(self):
        from forgepilot.budget import Budget, retry_at
        b = Budget(self.q)
        caps = dict(workers=2,attempts=2,seconds=30,day=1,project=1,run=1)
        with self.assertRaises(PermissionError):
            b.reserve('p','r','x','w',caps=caps,deadline=2)
        def spend(k):
            try:
                b.reserve('p',k,k,k,caps=caps,deadline=10,units=1,currency='BRL',
                          source='fixture',valid_until=20)
                return k
            except PermissionError:
                return ''
        with ThreadPoolExecutor(2) as pool:
            key = ''.join(pool.map(spend,['a','b']))
        self.assertEqual(len(key),1)
        b.settle(key)
        self.assertEqual(b.summary('p')[0]['missing'],1)
        self.assertFalse(spend('c'))
        b.settle(key,0)
        self.assertTrue(spend('d'))
        options = dict(opt_in=True,verified=True,certain=True)
        for reason in ('auth','unknown','quota','model'):
            self.assertIsNone(retry_at(reason,1,5,**options))
        self.assertEqual(retry_at('renewed',1,5,**options),1)
        self.assertIsNone(retry_at('network',1,5,4,**options))
