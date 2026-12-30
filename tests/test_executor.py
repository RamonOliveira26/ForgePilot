import tempfile
import unittest
from pathlib import Path
from forgepilot.executor import MODEL, prepare_call, verify, Fixture
from tests.test_projects import seed


class Executor(unittest.TestCase):
    def test_adapter(self):
        with tempfile.TemporaryDirectory() as d:
            root=seed(Path(d)/'src')
            stage=dict(stage='D-01',prompt='$(untrusted)',model=MODEL,reasoning_effort='high')
            argv,stdin=prepare_call(root,stage,Path(d)/'private')
            self.assertNotIn('untrusted',str(argv))
            self.assertIn('untrusted',stdin)
            self.assertRaises(ValueError,prepare_call,root,stage|{'model':'unknown'},d)
            msg=Fixture().apply(root,'D-01','42')
            self.assertIsNone(verify(msg,'D-01',['value.txt'])['observed'])
            self.assertRaises(ValueError,verify,msg,'D-02',[])

    def test_runner(self):
        import sys
        import os
        from forgepilot.runner import run
        if os.name!='posix':
            self.skipTest('requires POSIX')
        cmd=[sys.executable,'-c']
        self.assertEqual(run(cmd+['print(input())'],'.','hi')[1].strip(),'hi')
        self.assertRaises(TimeoutError,run,cmd+['import time;time.sleep(1)'],'.',timeout=0.05)
        with self.assertRaises((TimeoutError,ValueError)):
            run(cmd+['print("x"*1000)'],'.',limit=10)
PYsed -i '/^    names=git(root/ c\    if (root/".git").exists():\n        names=git(root,"ls-files","--cached","--others","--exclude-standard","-z").split(chr(0))\n    else:\n        names=[str(p.relative_to(root)) for p in root.rglob("*") if p.is_file()]' forgepilot/context.py
python scripts/check.py
