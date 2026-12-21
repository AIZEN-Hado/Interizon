import unittest,tempfile
import numpy as np
from active import P,M,information,MEANINGS,run
from active_session import Session

class ActiveTests(unittest.TestCase):
    def test_likelihood(self):
        np.testing.assert_allclose(P.sum(axis=-1),1)
        b=np.full((1,M,2),1/(2*M))
        g=information(b)[0]
        self.assertTrue(np.all(g>=0))
        self.assertGreater(g[4],g[0])
        b[:]=0
        b[0,0,:]=.5
        np.testing.assert_allclose(information(b),0,atol=1e-12)

    def test_unidentifiable(self):
        for i,(u,f,s,r) in enumerate(MEANINGS):
            j=MEANINGS.index((u,f,-s,r))
            np.testing.assert_array_equal(P[:4,i,0],P[:4,j,1])
        self.assertEqual(run(1,"single","gain")["accepted"],0)

    def test_replay(self):
        with tempfile.TemporaryDirectory() as d:
            x=Session(d+"/db","expression")
            for _ in range(3):
                a=x.propose()
                x.record(a,int(P[a,0,0].argmax()))
            prev=x.belief.copy()
            x.db.close()
            y=Session(d+"/db","expression")
            np.testing.assert_array_equal(prev,y.belief)
            while y.remaining:
                a=y.propose()
                y.record(a,int(P[a,0,0].argmax()))
            self.assertEqual(y.suggestion(0),MEANINGS[0])
            self.assertIsNone(y.suggestion(.02))
            with self.assertRaises(ValueError): y.record(0,1)
            y.db.close()
