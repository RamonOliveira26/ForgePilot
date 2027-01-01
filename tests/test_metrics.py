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

    def test_windows(self):
        from tempfile import TemporaryDirectory
        from pathlib import Path
        from dataclasses import replace
        from forgepilot.efficiency import Window,examine,preview
        sample = dict(passed=True,tokens=10,bytes=20)
        a = Window('p','v','mock','fixed','demo',0,1,(sample,)*3)
        b = replace(a,start=1,end=2,rows=(sample,sample,dict(sample,passed=False,tokens=80,bytes=1)))
        with TemporaryDirectory() as d:
            home = Path(d)
            check = lambda w:examine(home,'p',a,w)
            self.assertIn('tokens',check(b)['alerts'])
            check(b)
            self.assertEqual(len(list(home.rglob('*.json'))),1)
            self.assertIsNone(preview(replace(b,rows=()),'p'))
            self.assertFalse(preview(b,'p')['applied'])
            self.assertEqual(check(replace(b,rows=({**sample,'tokens':None},)*3))['status'],'insufficient')
            for w in (a,replace(b,revision='next')):
                with self.assertRaises(ValueError):
                    check(w)
            with self.assertRaises(PermissionError):
                check(replace(b,project='foreign'))
