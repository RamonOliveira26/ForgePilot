import unittest
from forgepilot.planner import schedule


def step(name, *parents):
    return dict(stage=name,depends_on=list(parents),target='F',reasoning_effort='high')


class Planner(unittest.TestCase):
    def test_order(self):
        rows=[step('a'),step('b','a'),step('c','a'),step('d','b','c')]
        self.assertEqual(schedule(rows,{'F':1})['order'], list('abcd'))
        rows[1]['target']='missing'
        self.assertEqual(schedule(rows,{'F':1})['order'],list('ac'))
        rows[0]['depends_on']=['d']
        self.assertRaises(ValueError,schedule,rows,{})

    def test_approval(self):
        from forgepilot.planner import preview,approve,require
        plan=dict(steps=[step('a')],source='x',normalized='y')
        v=preview(plan,{'F':1},{'attempts':2})
        a=approve(v,v['approval'],10,10)
        require(v,a,11)
        self.assertRaises(PermissionError,require,v,a,20)
        self.assertRaises(PermissionError,require,preview(plan,{'F':2},{}),a,11)
