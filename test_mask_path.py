import unittest,math,itertools
from mask_path import MASKS,proposals,recover
from burst import stream,assess
from fault_planning import consensus

class Tests(unittest.TestCase):
    def test_max_margins(self):
        t=[(0,6,0,1),(1,0,2,4),(4,2,4,7)]
        best,gaps=proposals(t)
        maxima=[{} for _ in t]
        for ms in itertools.product(MASKS.tolist(),repeat=len(t)):
            last=0
            score=0
            for m in ms:
                score+=math.log(1.25 if m==last else .25)
                score-=.45*bool(m)+2.55*(m!=last and m!=0)
                last=m
            for d,m in zip(maxima,ms):d[m]=max(d.get(m,-math.inf),score)
        for m,g,d in zip(best,gaps,maxima):
            order=sorted(d.values(),reverse=True)
            self.assertAlmostEqual(d[m],order[0])
            self.assertAlmostEqual(g,order[0]-order[1])
    def test_inconsistent(self):
        with self.assertRaises(ValueError): proposals([(0,1,0,2),(1,0,0,0)])
    def test_no_change_on_abstention(self):
        for kind in ('double','burst','single','clean'):
            t,truth=stream(7712,kind)
            self.assertEqual(recover(t,margin=math.inf),t)
            u=consensus(t)
            self.assertEqual(len(u),160)
            self.assertTrue(all(r[3]==s[0] for r,s in zip(u,u[1:])))
            self.assertTrue(all(r[1:3]==s[1:3] for r,s in zip(t,u)))
    def test_count_wrong(self):
        t=[(0,1,0,2)]
        self.assertEqual(assess(t,[(0,1,0,3)],[0,4])['wrong'],1)
