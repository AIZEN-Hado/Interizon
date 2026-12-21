import unittest
import numpy as np
from jitter import execute,schedule,world,estimate,trial
from lag import simulate
from switch import paths
from deadlines import experiment
import itertools

class TimingTests(unittest.TestCase):
    def test_collision(self):
        self.assertEqual(execute(np.array([0,1]),np.arange(6),np.array([2,1])).tolist(),[0,0,0,3,3,3])

    def test_equivalence(self):
        rng=np.random.default_rng(17)
        order,d=world(19)
        a=rng.integers(7,size=160)
        lags=schedule(a,np.tile(d,(160,1)),0,rng)
        np.testing.assert_array_equal(execute(a,order,lags),simulate(np.r_[a,6,6,6],order,d))

    def test_backtracking(self):
        loss=np.random.default_rng(52).random((5,2,3))
        g,seq=paths(loss,.4)
        def cost(k,s):
            return sum(loss[t,k,i] for t,i in enumerate(s))+.4*np.count_nonzero(np.diff(s))
        self.assertAlmostEqual(cost(g,seq[:,g]),min(cost(k,s) for k in range(2)
            for s in itertools.product(range(3),repeat=5)))

    def test_settled(self):
        for row in trial(9201,'repeat'):
            if row['mapping']==6:self.assertEqual(row['settled'],64)

    def test_deadline(self):
        for row in experiment(9210,'individual'):
            self.assertLessEqual(row['lasting'],row['hit'])
            self.assertLessEqual(row['lasting'],row['settled'])
            if row['mode']=='known_base':self.assertEqual(row['settled'],63)
