import unittest
import tempfile
from pathlib import Path
from forgepilot.context import select
from tests.test_projects import seed


class Context(unittest.TestCase):
    def test_index(self):
        with tempfile.TemporaryDirectory() as d:
            root=seed(Path(d)/'src')
            (root/'a.py').write_text('def example(): pass')
            (root/'secret.py').write_text('private')
            (root/'b.py').symlink_to(root/'secret.py')
            a=select(root,'example')
            self.assertEqual(list(a),['a.py'])
            self.assertGreater(a['a.py']['score'],0)
            (root/'a.py').write_text('def changed(): pass')
            self.assertEqual(select(root,'example',a)['a.py']['score'],0)

    def test_pack(self):
        from forgepilot.context import pack
        a=('fix', ['test first'], ['foo','foo','foo'])
        self.assertLess(pack(*a)['bytes'],pack(*a,compact=False)['bytes'])
        self.assertIn('test first',pack(*a)['payload'])
        self.assertRaises(ValueError,pack,*a,limit=2)
        self.assertRaises(ValueError,pack,'secret=hidden',[],[])

    def test_memory(self):
        from unittest.mock import patch
        from forgepilot.memory import remember,recall,cli
        with tempfile.TemporaryDirectory() as d,patch.dict('os.environ',FORGEPILOT_HOME=d):
            proof=dict(stage='A',tree='b',head='h',checks='ok',prompt='private')
            remember('p','r',proof,'B')
            self.assertNotIn('private',str(recall('p','r','h')))
            self.assertIsNone(recall('p','r','x'))
            self.assertIsNone(recall('other','r','h'))
            cli(['memory','forget','p'])
            self.assertIsNone(recall('p','r','h'))
