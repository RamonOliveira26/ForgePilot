import unittest
import tempfile
from pathlib import Path
from tests.test_projects import seed
from forgepilot.projects import git
from forgepilot.review import inventory
from forgepilot.commit import commit
from forgepilot.plans import digest


class Commit(unittest.TestCase):
    def setUp(self):
        temp=tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.home=Path(temp.name)/'state'
        self.root=r=seed(Path(temp.name)/'repo')
        git(r,'config','user.name','Fixture')
        git(r,'config','user.email','demo@example.invalid')
        self.base=git(r,'rev-parse','HEAD')
        (r/'value.txt').write_text('ok')
        self.step=dict(stage='D-01',commit_message='feat: change',commit_trailer='Demo-Step: D-01')
        self.files=inventory(r,['value.txt'])
        self.proof=dict(passed=True,input=digest(self.files),proof='fixture')

    def save(self):
        return commit(self.root,self.home,self.base,self.step,self.files,self.proof)

    def test_commit(self):
        self.assertEqual(self.save()['base'],self.base)
        self.assertRaises(ValueError,self.save)
        self.assertEqual(git(self.root,'rev-list','--count','HEAD'),'2')

    def test_changed(self):
        (self.root/'value.txt').write_text('new')
        self.assertRaises(ValueError,self.save)

    def test_recovery(self):
        from forgepilot.recovery import reconcile
        from unittest.mock import patch
        from forgepilot.ledger import record
        def crash(home,key,data):
            if home.name=='receipts':
                raise OSError('lost reply')
            record(home,key,data)
        with patch('forgepilot.commit.record',crash):
            self.assertRaises(OSError,self.save)
        for apply,state in [(False,'recoverable'),(True,'recovered'),(True,'complete')]:
            self.assertEqual(reconcile(self.root,self.home,'D-01',apply)['state'],state)
        self.assertEqual(git(self.root,'rev-list','--count','HEAD'),'2')
