from tests import test_panel
from forgepilot import bridge


class Host(test_panel.Panel):
    test_dashboard = test_review = None

    def test_read(self):
        job = self.run_fixture()
        second = self.run_fixture()
        p = bridge.pair(job,'alpha','run1')
        b = bridge.pair(second,'beta','run2')
        h = {'authorization':'Bearer '+p['token']}
        self.client.headers.pop('origin')
        get = self.client.get
        url = '/v1/runs/run1'
        self.assertEqual(get(url).status_code,403)
        self.assertEqual(get(url,headers=h|{'x-audience':'other'}).status_code,403)
        self.assertEqual(get(url,headers=h|{'x-contract-version':'2'}).status_code,400)
        self.assertEqual(get('/v1/runs/run2',headers=h).status_code,403)
        self.assertEqual(get(url,headers=h).json()['sequence'],6)
        events = url+'/events'
        first = get(events+'?limit=2',headers=h).json()
        self.assertEqual(first,get(events+'?limit=2',headers=h).json())
        rest = get(events+'?after='+first['cursor'],headers=h).json()
        self.assertEqual(rest['events'][0]['sequence'],3)
        self.assertNotIn(job,str(rest))
        self.assertEqual(get(events+'?after=bogus',headers=h).status_code,410)
        bridge.revoke(p['binding'])
        self.assertEqual(get(url,headers=h).status_code,403)
        self.assertEqual(get('/v1/runs/run2',headers={'authorization':'Bearer '+b['token']}).status_code,200)

    def test_decisions(self):
        import time
        from concurrent.futures import ThreadPoolExecutor
        from forgepilot.actions import SCOPES,enroll,sign
        job = self.post('register')['job']
        v = self.post('import',job=job)['view']
        self.post('approve',job=job,approval=v['approval'])
        p = bridge.pair(job,'alpha','run1',bridge.READ|SCOPES)
        secret = enroll(p['binding'],'phone')
        self.client.headers.pop('origin')
        self.client.headers['authorization']='Bearer '+p['token']
        post = self.client.post
        url = '/v1/requests'
        body = dict(version=1,request_id='one',run='run1',device='phone',origin='android',action='start')
        for extra in [dict(device='other'),dict(origin='lifecore'),dict(action='approve')]:
            self.assertEqual(post(url,json=body|extra).status_code,403)
        challenge = post(url,json=body).json()['challenge']
        stamp = int(time.time())
        def answer(c,accept):
            return dict(device='phone',authenticated=stamp,accept=accept,proof=sign(secret,c,accept,stamp))
        self.assertEqual(post(url+'/one/decision',json=answer(challenge,False)).json()['status'],'rejected')
        challenge = post(url,json=body|{'request_id':'two'}).json()['challenge']
        route = url+'/two/decision'
        self.assertEqual(post(route,json=answer(challenge|{'action':'pause'},True)).status_code,403)
        call = lambda _:post(route,json=answer(challenge,True)).json()['receipt']
        with ThreadPoolExecutor(2) as pool:
            ids = list(pool.map(call,range(2)))
        self.assertEqual(ids,[call(1)]*2)
        with bridge.database().tx() as db:
            self.assertEqual(db.execute('SELECT count(*) FROM commands').fetchone()[0],1)
            self.assertEqual(db.execute('SELECT state FROM jobs').fetchone()[0],'done')
        bridge.revoke(p['binding'])
        self.assertEqual(post(route,json=answer(challenge,True)).status_code,403)
