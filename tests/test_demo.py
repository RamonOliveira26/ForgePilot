from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
from forgepilot.demo import run_demo
from forgepilot.projects import git


class Demo(unittest.TestCase):
    def test_restart(self):
        with tempfile.TemporaryDirectory() as d, patch.dict('os.environ',FORGEPILOT_HOME=d):
            self.assertRaises(PermissionError,run_demo,'example',False)
            self.assertRaises(InterruptedError,run_demo,'example',True,True)
            r=run_demo('example',True)
            self.assertEqual((r['commits'],r['attempts'],r['real_calls']),(3,4,0))
            self.assertEqual(r,run_demo('example',True))
            root=Path(d)/'demos/example/copy'
            self.assertEqual((root/'value.txt').read_text(),'3')
            self.assertEqual(git(root,'status','--porcelain'),'')
            for n,receipt in enumerate(r['receipts'],1):
                self.assertEqual(git(root,'show','-s','--format=%T',receipt['head']),receipt['tree'])
                self.assertEqual(git(root,'show','-s','--format=%B',receipt['head']),
                                 f'feat(demo): write value {n}\n\nDemo-Step: DEMO-{n:02}')
            self.assertEqual([x['passed'] for x in r['measurements']],[True,False,True,True])
            self.assertEqual(len(r['measurements']),4)
            (root/'value.txt').write_text('changed')
            self.assertRaises(ValueError,run_demo,'example',True)
