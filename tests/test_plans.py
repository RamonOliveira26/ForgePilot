import unittest
from forgepilot.plans import blocks, native


class Plans(unittest.TestCase):
    def test_fence(self):
        self.assertEqual(native("~~~~text\n### FP-01 · false\n~~~\n~~~~"),[])
        self.assertRaises(ValueError,list,blocks("~~~json\n{}"))
        self.assertRaises(ValueError,native,'### FP-01 · t\n~~~json\n{"stage":"FP-01","stage":"FP-01"}\n~~~')

    def test_legacy(self):
        from forgepilot.legacy import read
        self.assertRaises(ValueError,read,'### 01 · t\n~~~yaml\n!!python/object\n~~~')
        sample = '### RI-09A · t\n(high)\n~~~text\nExecute RI-09A a\ndocs(a): example\n~~~'
        self.assertTrue(read(sample)[0]['review'])

    def test_af(self):
        from forgepilot.legacy import agentforge
        data=''.join(f'#### {n:03} · t\n~~~text\nx\nCommit único\ndocs: t\nAgentForge-Step: {n:03}\n~~~\n' for n in range(1,101))
        self.assertEqual(len(agentforge(data)),100)
        self.assertRaises(ValueError,agentforge,data.replace('079','078'))

    def test_numeric_metadata(self):
        from forgepilot.legacy import read
        for project,count in [('LifeCore',26),('BidPilot',22)]:
            data='## Settings\n~~~yaml\n{"project":"'+project+'"}\n~~~\n'
            for i in range(1,count+1):
                data+=f'### {i}\n~~~yaml\n{{"stage":{i}}}\n~~~\n~~~text\nExample\n~~~\n'
            rows=read(data)
            self.assertEqual(rows[-1]['source_stage'],count)
            self.assertEqual(rows[-1]['target'],project)
