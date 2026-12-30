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
