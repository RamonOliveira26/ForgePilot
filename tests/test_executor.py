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
