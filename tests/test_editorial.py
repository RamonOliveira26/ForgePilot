"""M18. Fake receiver for POST /api/v1/integrations/forgepilot/events."""
from tests import test_panel
from forgepilot import bridge
from forgepilot.plans import digest


class Receiver:
    def __init__(self):
        self.accepted = {}

    def post(self, binding, event):
        if event['schema_version']!=1:
            raise ValueError('version')
        key = binding,event['event_id']
        fact = dict(event,trust='live',count=1,alias='demo')
        signature = digest(fact)
        previous = self.accepted.setdefault(key,signature)
        if previous!=signature:
            raise ValueError('conflict')
        return dict(schema_version=1,event_id=key[1],receipt_id='r'+previous[:32],result='stored')


class M18(test_panel.Panel):
    test_dashboard = test_review = None

    def test_editorial(self):
        job = self.run_fixture()
        pair = lambda **kw:bridge.pair(job,'project-a','run-a',audience='postpilot',own='self-id',**kw)
        for name in ('PostPilot','pp_sentinel','private/token','bad alias'):
            with self.assertRaises(ValueError):
                pair(alias=name)
        with self.assertRaises(ValueError):
            pair(alias='demo',scopes=bridge.CONTROL)
        p = pair(alias='demo')
        self.assertFalse(p['contract_confirmed'])
        self.client.headers.pop('origin')
        self.client.headers['authorization']='Bearer '+p['token']
        get = self.client.get
        url = '/v1/runs/run-a'
        self.assertEqual(get('/v1/projects').json()['projects'],[{'project_ref':'project-a'}])
        self.assertEqual(get(url).json()['sequence'],6)
        self.assertEqual(get(url,headers={'x-audience':'control'}).status_code,403)
        self.assertEqual(get(url,headers={'x-contract-version':'0'}).status_code,400)
        self.assertEqual(get(url+'/changes').status_code,403)
        for route in ('/v1/requests','/v1/requests/x/decision','/v1/requests/x/cancel'):
            self.assertEqual(self.client.post(route,json={}).status_code,403)
        receiver = Receiver()
        base = url+'/events?limit=2'
        target = base
        for page in range(3):
            data = get(target).json()
            self.assertEqual(data,get(target).json())
            self.assertNotIn(job,str(data))
            for i,event in enumerate(data['events']):
                self.assertEqual(event['sequence'],page*2+i+1)
                self.assertEqual(set(event),set('schema_version project_ref run_ref event_id sequence state category occurred_at revision public_ref'.split()))
                self.assertIsNone(event['public_ref'])
                post = lambda e:receiver.post(p['binding'],e)
                self.assertEqual(post(event),post(event))
                with self.assertRaises(ValueError):
                    post(event|dict(category='review'))
            target = base+'&after='+data['cursor']
        self.assertEqual(len(receiver.accepted),6)
        with self.assertRaises(ValueError):
            post(event|dict(schema_version=2))
        with bridge.database().tx() as db:
            db.execute('DELETE FROM milestones WHERE job=? AND seq=3',(job,))
        recovered = get(url+'/events').json()['events']
        self.assertEqual([e['sequence'] for e in recovered],list(range(1,7)))
        for event in recovered:
            post(event)
        self.assertEqual(len(receiver.accepted),6)
        self.assertFalse(get(target).json()['events'])
        with bridge.database().tx() as db:
            db.execute('UPDATE positions SET expires=0')
        self.assertEqual(get(target).status_code,410)
        self.assertEqual(get(base).json()['events'][0]['sequence'],1)
        bridge.revoke(p['binding'])
        self.assertEqual(get(base).status_code,403)
