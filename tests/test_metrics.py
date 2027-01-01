import unittest
from forgepilot.forecast import forecast


class Timing(unittest.TestCase):
    def test_diamond(self):
        spec = dict(project='p',tool='git',model='mock',effort='high',human=10)
        steps = {k:dict(spec,deps=list(d)) for k,d in zip('abcd',['','a','a','bc'])}
        self.assertEqual(forecast(steps,[],1,0)['seconds'],40)
        self.assertEqual(forecast(steps,[],2,0)['seconds'],30)
        rows = [dict(spec,process=t) for t in [1,2,200]]
        rows.append(dict(spec,model='other',process=100))
        self.assertEqual(forecast(steps,rows,2,0)['critical'],6)
        steps['a']['windows'] = [(10,30)]
        self.assertEqual(forecast(steps,[],2,0)['seconds'],40)
        steps['b']['ready'] = None
        self.assertIsNone(forecast(steps,[],2,0)['finish'])
