import unittest
from forgepilot.tokens import Usage, measure, aggregate


class Tokens(unittest.TestCase):
    def test_usage(self):
        a = ('a', Usage("fixture", 40))
        b = ('b', Usage("fixture", 90))
        self.assertEqual(aggregate([a,b,b], True).input_tokens, 90)
        self.assertEqual(aggregate([a,a,('c',Usage("fixture",50))]).input_tokens,90)
        self.assertIsNone(aggregate([a]).output_tokens)
        self.assertRaises(ValueError, Usage, 'fixture', -1)
        self.assertRaises(ValueError, measure, 'a', None, 10)
        self.assertEqual(measure('á🦊')['bytes'],6)
        self.assertIsNone(measure('')['estimated_tokens'])
