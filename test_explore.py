import unittest,tempfile
from pathlib import Path
import numpy as np
from explore import Explorer
from world import evidence
from explore_bench import trial

class ExploreTests(unittest.TestCase):
    def test_lookahead(self):
        m=Explorer((4,3),'value',5)
        m.commit(np.array([[5,0,1],[3,1,0],[0,2,5],[0,0,0]]))
        x=np.array([[1,0,0],[0,1,0],[0,0,0],[0,0,0]])
        q,_,w=m.forecast(x)
        brute=[]
        for a in range(4):
            expected=0.
            for y in range(3):
                after=x.copy()
                after[a,y]+=1
                expected+=q[a,y]*m.forecast(after)[0].max(axis=1).mean()
            brute.append(expected)
        np.testing.assert_allclose(m.value(x,w),brute,atol=1e-12)

    def test_journal(self):
        m=Explorer((5,3),'full',70)
        rng=np.random.default_rng(15)
        old=[]
        for i in range(48):
            x=np.zeros((5,3),int)
            for _ in range(5):
                a,p=m.select(x)
                y=rng.integers(3)
                m.feedback(a,y,p)
                x[a,y]+=1
            m.commit(x)
            if (i+1)%8==0:
                before=evidence(m.bank).sum()
                m.revise()
                self.assertGreaterEqual(evidence(m.bank).sum()+1e-7,before)
            old.append(m.assignments.copy())
        self.assertTrue(m.edits)
        with tempfile.TemporaryDirectory() as d:
            path=Path(d)/'session.npz'
            m.save(path)
            restored=Explorer.replay(path)
            for i,labels in enumerate(old,1): self.assertEqual(restored.snapshot(i),labels)
            np.testing.assert_array_equal(m.bank,restored.bank)
            np.testing.assert_array_equal(m.error,restored.error)
            self.assertEqual(m.select(x)[0],restored.select(x)[0])

    def test_all_actions(self):
        r=trial(72,"stable",10,"balanced")
        self.assertEqual(r['total'],768)
        self.assertEqual(r['breadth'],8)
