import os
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch
from fastapi.testclient import TestClient
from forgepilot.app import create_app


class Panel(TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        env = patch.dict(os.environ,FORGEPILOT_HOME=tmp.name)
        env.start()
        self.addCleanup(env.stop)
        self.app = create_app()
        origin = 'http://127.0.0.1:8071'
        self.client = TestClient(self.app,base_url=origin,headers={'origin':origin})
        key = self.app.state.sessions.issue('owner','local','pair',())
        self.client.headers['x-csrf'] = self.client.post('/session',headers={'x-pairing':key}).json()['csrf']

    def post(self, action, **params):
        res = self.client.post('/console',json={'action':action,**params})
        self.assertEqual(res.status_code,200,res.text)
        return res.json()

    def run_fixture(self):
        job = self.post('register')['job']
        view = self.post('import',job=job)['view']
        args = dict(job=job,approval=view['approval'])
        self.post('approve',**args)
        self.assertEqual(self.post('start',**args)['state'],'done')
        self.assertEqual(self.post('start',**args)['completed'],3)
        return job

    def test_dashboard(self):
        self.run_fixture()
        self.assertIsNone(self.post('list')[0]['stats']['tokens'])
        self.client.post('/logout')
        self.assertEqual(self.client.post('/console',json={'action':'list'}).status_code,403)

    def test_review(self):
        job = self.run_fixture()
        data = self.post('review',job=job)
        row = data['rows'][0]
        self.assertIn('value.txt',row['diff'])
        params = dict(job=job,revision=data['revision'],item=row['stage'],commit=row['commit'])
        self.post('assess',**params)
        self.assertEqual(self.post('export',job=job)['accepted'],1)
        for other in ['../outside','0'*24]:
            res = self.client.post('/console',json={'action':'review','job':other})
            self.assertEqual(res.status_code,404)
        reader = self.app.state.sessions.issue('owner','local','panel',('read',))
        self.client.cookies.clear()
        self.client.cookies.set('fp',reader)
        self.assertEqual(self.client.post('/console',json=dict(action='assess',**params)).status_code,403)
