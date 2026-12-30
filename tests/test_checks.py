import tempfile
from pathlib import Path
import unittest
import os
from forgepilot.checks import check


class Checks(unittest.TestCase):
    def test_checks(self):
        self.assertRaises(PermissionError,check,'.','python')
        self.assertRaises(PermissionError,check,'.','run arbitrary')
        if os.name=='posix':
            with tempfile.TemporaryDirectory() as d:
                (Path(d)/'value.txt').write_text('abc')
                self.assertTrue(check(d,'fixture','abc')['passed'])
                self.assertFalse(check(d,'fixture','wrong')['passed'])

    def test_cache(self):
        from forgepilot.cache import Auxiliary, REQUIRED
        cache=Auxiliary()
        base={k:'v1' for k in REQUIRED}
        def success():
            return dict(passed=True,complete=True)
        for status in ('miss','hit'):
            self.assertEqual(cache.evaluate(base,success,kind='auxiliary')[1],status)
        for k in REQUIRED:
            self.assertEqual(cache.evaluate(base|{k:'v2'},success,kind='auxiliary')[1],'miss')
        self.assertFalse(cache.evaluate(base,lambda:{'passed':False})[0]['passed'])
        next(iter(cache.rows.values()))[2]['passed']=False
        self.assertEqual(cache.evaluate(base,success,kind='auxiliary')[1],'miss')

    def test_review(self):
        from forgepilot.review import inventory,repair
        from tests.test_projects import seed
        with tempfile.TemporaryDirectory() as d:
            p=seed(Path(d)/'repo')
            (p/'test.py').touch()
            self.assertRaises(PermissionError,inventory,p,['test.py'])
            calls=[]
            self.assertTrue(repair(lambda n,e:calls.append(n),lambda:dict(passed=len(calls)==2))['passed'])
            self.assertEqual(calls,[0,1])
            self.assertRaises(ValueError,repair,lambda n,e:None,lambda:dict(passed=False))

    def test_budget(self):
        from forgepilot.policy import reserve,finish
        with tempfile.TemporaryDirectory() as d:
            h=Path(d)
            self.assertRaises(PermissionError,reserve,h,'op',effort='low')
            self.assertRaises(PermissionError,reserve,h,'op',hard_limit=10)
            self.assertEqual(reserve(h,'op'),1)
            self.assertRaises(PermissionError,reserve,h,'op')
            finish(h,'op',1,'failed')
            self.assertEqual(reserve(h,'op','failed'),2)
            finish(h,'op',2,'failed')
            self.assertRaises(PermissionError,reserve,h,'op','failed')
