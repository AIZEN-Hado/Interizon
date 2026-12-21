import unittest
import numpy as np
from effects import Profiles,score,calibrate,canonical_after,bracket,decode
from language import bm25,links,words
from scipy.sparse import csr_matrix

class MeaningTests(unittest.TestCase):
    def test_two_signs(self):
        p=Profiles()
        for name,after in [('up',8),('down',2),('new',8)]:
            p.observe(f'a {name} b','place',{'a':0,'b':1},{1:5},{1:after})
        X=p.matrix(['up','down','new'])
        self.assertEqual(decode(score(X,2,['change']))[0],-1)
        self.assertEqual(decode(score(X,2,['signed']))[0],0)

    def test_missing_and_swap(self):
        p=Profiles()
        for t in ['a sees b','b spots a','a watches b']:
            p.observe(t,'place',{'a':0,'b':1},{1:5},None)
        X=p.matrix(['sees','spots','watches'])
        self.assertEqual(decode(score(X,2,['signed']))[0],-1)
        self.assertEqual(decode(score(X,2,['role']))[0],0)

    def test_orientation(self):
        pairs={1:[(-1,1)]*8+[(1,1)],2:[(1,1)]*4,3:[(1,1)]*7+[(1,-1)]*2}
        self.assertEqual(calibrate(pairs),{1:-1,2:0,3:0})
        self.assertEqual(canonical_after({1:4,2:1},{1:3,2:2},calibrate(pairs)),{1:5})
        self.assertEqual(bracket({1:1,2:-1,3:1},{1:-1,2:-1}),{1:0,2:-1,3:0})

    def test_words_and_graph(self):
        self.assertIn('not',words("I didn't pay"))
        x=csr_matrix([[1.,2.],[0.,1.]])
        self.assertTrue(np.all(np.isfinite(bm25(x).data)))
        g=links(csr_matrix([[1.,.5],[.5,1.]]),['apple','pear'],np.array([20,30]))
        np.testing.assert_array_equal(g.toarray(),[[0,.25],[.25,0]])
