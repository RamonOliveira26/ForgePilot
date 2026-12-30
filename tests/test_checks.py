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
