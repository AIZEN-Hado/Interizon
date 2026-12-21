import unittest
from lag import simulate,world,features,fit,transitions,np
from lag_drift import trial_drift
from lag_residual import evaluate

class LagTests(unittest.TestCase):
    def test_collision(self):
        self.assertEqual(simulate([0,1,6],range(6),[2,1,1,1,1,1]).tolist(),[0,0,0,3])
    def test_context(self):
        self.assertEqual(simulate([1,0,6],range(6),[1]*6,True).tolist(),[0,0,2,7])
    def test_no_future(self):
        a=[1,2,3,4,5]
        np.testing.assert_array_equal(features(a)[:4],features(a[:3]+[0,0])[:4])
    def test_oracle(self):
        a=np.random.default_rng(77).integers(7,size=256)
        s=simulate(a,*world(4))
        for mode in ['independent','queue','history']:
            code=fit(a,s,mode)
            np.testing.assert_array_equal(transitions(a,code),s[:-1]^s[1:])
    def test_drift(self):
        for r in trial_drift(7802,True):
            if r['complete']: self.assertEqual(r['endpoint'],64)
    def test_conditional(self):
        self.assertEqual(list(evaluate(7601,0))[-1]['endpoint'],64)
