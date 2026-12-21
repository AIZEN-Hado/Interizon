import unittest
from noisy import collect,environment
from path_repair import repair,reconcile
from collect_walk import walk
from itertools import product
import math
from collections import Counter

class RepairTests(unittest.TestCase):
    def test_controls(self):
        f=environment(6001)
        for policy in ('guided','balanced'):
            t=collect(f,6001,policy,'clean')
            self.assertEqual(walk(f,6001,policy),t)
            self.assertEqual(t,repair(t))
            self.assertEqual(t,reconcile(t))

    def test_shared(self):
        t=collect(environment(6601),6601,'guided','shared')
        self.assertEqual(t,repair(t))
        self.assertEqual(t,reconcile(t))

    def test_optimum(self):
        t=collect(environment(6301),6301,'guided','independent',.7)[:10]
        options=[{r[3],s[0]} for r,s in zip(t,t[1:])]
        counts=Counter((p,x^y) for x,p,a,y in t)
        def value(path):
            return sum(math.log(.25+counts[p,path[i]^path[i+1]]) for i,(_,p,a,_) in enumerate(t))
        best=max(value((t[0][0],*seq,t[-1][3])) for seq in product(*options))
        result=repair(t)
        self.assertAlmostEqual(value([t[0][0]]+[r[3] for r in result]),best)
        for i,r in enumerate(result[:-1]):
            self.assertEqual(r[3],result[i+1][0])
            self.assertIn(r[3],options[i])
