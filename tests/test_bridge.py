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
