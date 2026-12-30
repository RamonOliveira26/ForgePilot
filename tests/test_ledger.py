import unittest
from unittest.mock import patch
from tempfile import TemporaryDirectory
from forgepilot.ledger import Path, atomic, read, lock, record


class Ledger(unittest.TestCase):
    def test_durability(self):
        with TemporaryDirectory() as d:
            root = Path(d)
            record(root, 'FP-01', {'stage': 1})
            with self.assertRaises(ValueError):
                record(root, 'FP-01', {'stage': 2})
            with patch.object(Path, 'replace', side_effect=OSError):
                with self.assertRaises(OSError):
                    atomic(root/'FP-01.json', {})
            self.assertEqual(read(root/'FP-01.json'), {'stage': 1})
            with lock(root), self.assertRaises(OSError), lock(root):
                self.fail()
