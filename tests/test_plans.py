import unittest
from forgepilot.plans import blocks, native


class Plans(unittest.TestCase):
    def test_fence(self):
        self.assertEqual(native("~~~~text\n### FP-01 · false\n~~~\n~~~~"),[])
        self.assertRaises(ValueError,list,blocks("~~~json\n{}"))
        self.assertRaises(ValueError,native,'### FP-01 · t\n~~~json\n{"stage":"FP-01","stage":"FP-01"}\n~~~')
