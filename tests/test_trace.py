from tempfile import TemporaryDirectory
from pathlib import Path
from unittest import TestCase
from forgepilot.trace import Trace, DIMENSIONS


def example(t):
    req = [dict(id=i,stages=['A'],criteria=['check'],files={'file':'v1'},
                tests={'test':'v1'},environment='fixture') for i in
           ('registration','recovery','payment','notifications')]
    rev = t.publish(req,'owner')
    for i,r in enumerate(req):
        for d in DIMENSIONS[:[3,2,2,0][i]]:
            t.record(t.project,rev,r['id'],d,dict(tree='v1',commit='abc',environment='fixture',
                     checks={'check':not (i==2 and d=='tested')}),reviewer='owner')
    return req,rev


class Requirements(TestCase):
    def test_history(self):
        with TemporaryDirectory() as tmp:
            t = Trace(Path(tmp),'one')
            req,rev = example(t)
            m = t.matrix()
            self.assertEqual([m[k]['tested']['status'] for k in m],
                             ['approved','approved','failed','pending'])
            self.assertEqual(m['recovery']['accepted']['status'],'pending')
            with self.assertRaises(PermissionError):
                t.record('two',rev,'payment','tested',{})
            with self.assertRaises(ValueError):
                t.publish([{'id':'missing'}],'owner')
            req[0]['tests']['test']='v2'
            t.publish(req,'owner')
            self.assertEqual(t.matrix()['registration']['accepted']['status'],'stale')
            with self.assertRaises(ValueError):
                t.record('one',rev,'payment','tested',{})
            (t.folder/(m['payment']['tested']['key']+'.json')).unlink()
            self.assertEqual(t.matrix()['payment']['tested']['status'],'stale')
