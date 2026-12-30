import unittest
from forgepilot.benchmark import benchmark, summarize, saving, markdown


class Benchmark(unittest.TestCase):
    def test_pairs(self):
        r=benchmark()
        self.assertEqual(r['trials'],72)
        self.assertEqual(r['failures'],0)
        self.assertGreater(r['saved_pct'],0)
        self.assertEqual(markdown(r),markdown(benchmark()))
        self.assertRaises(ValueError,summarize,r['observations'][:-1])
        self.assertIsNone(saving(0,0))
        self.assertLess(saving(1,2),0)
