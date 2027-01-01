from tempfile import TemporaryDirectory
from pathlib import Path
from unittest import TestCase
from forgepilot.trace import Trace, DIMENSIONS


def example(t,owner='owner'):
    req = [dict(id=i,stages=['A'],criteria=['check'],files={'file':'v1'},
                tests={'test':'v1'},environment='fixture') for i in
           ('registration','recovery','payment','notifications')]
    rev = t.publish(req,owner)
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

    def test_export(self):
        import os
        from unittest.mock import patch
        from forgepilot.reports import audit,export,retrieve
        from forgepilot.demo import run_demo
        from forgepilot.projects import git
        with TemporaryDirectory() as tmp, patch.dict(os.environ,FORGEPILOT_HOME=tmp):
            root = Path(tmp)
            t = Trace(root,'one')
            self.assertEqual(audit(t,{},'owner')['planned'],0)
            req,_ = example(t)
            req[-1]['id']='<script>'
            t.publish(req,'owner')
            report = run_demo('audit',True)
            doc = audit(t,report,'owner')
            self.assertEqual(len(doc['changes'][-1]['removed']),1)
            out = export(root/'private',doc,0)
            self.assertNotIn('<script>',(out/'report.md').read_text())
            self.assertEqual(retrieve(out,'owner',1)['delivered'],3)
            with self.assertRaises(PermissionError):
                retrieve(out,'owner',901)
            repo = root/'demos/audit/copy'
            self.assertEqual(git(repo,'rev-parse','HEAD'),doc['commits'][-1]['head'])
            self.assertFalse(git(repo,'status','--porcelain'))
