from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
import numpy as np
from world import World,predictive,evidence
from world_bench import experiment

class DiscoveryTests(unittest.TestCase):
    def test_likelihood(self):
        x=np.zeros((5,3),int)
        x[2,1]=1
        self.assertAlmostEqual(np.exp(evidence(x)),1/3)
        np.testing.assert_allclose(predictive(x).sum(1),1)

    def test_birth(self):
        w=World(5,3)
        x=np.zeros((5,3),int)
        x[:,0]=10
        self.assertEqual(w.commit(x),(0,True))
        self.assertEqual(w.commit(x),(0,False))
        self.assertEqual(w.commit(np.roll(x,1,1)),(1,True))
        self.assertEqual(w.bank.sum(),150)

    def test_blind(self):
        x=np.zeros((8,4),int)
        x[:6,0]=3
        w=World(8,4)
        w.commit(x)
        np.testing.assert_allclose(predictive(w.bank)[0,6:],.25)
        self.assertLess(w.choose(x),6)
        with self.assertRaises(ValueError): w.choose(x,np.zeros(8,bool))

    def test_persistence(self):
        with TemporaryDirectory() as d:
            path=Path(d)/'world.npz'
            w=World(6,4,'coverage',34)
            w.save(path)
            self.assertEqual(len(World.replay(path).bank),0)
            for _ in range(6):
                x=np.zeros((6,4),int)
                for i in range(8):
                    x[w.choose(x),i%4]+=1
                w.commit(x)
            w.save(path)
            v=World.replay(path)
            np.testing.assert_array_equal(v.bank,w.bank)
            self.assertEqual(v.choose(x),w.choose(x))

    def test_paired(self):
        for p in ('balanced','gain'):
            r=experiment(10,6,'near',p,matched=True)
            self.assertEqual(r['held'],84)
            self.assertEqual(r['tp']+r['fn'],6)
            self.assertEqual(r['tp']+r['fp'],r['discovered'])
