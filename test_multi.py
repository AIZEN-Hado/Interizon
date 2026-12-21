import unittest
from multistep import dynamics,plan,execute,Model
from conditional import Conditional

class MultiTests(unittest.TestCase):
    def test_delay(self):
        f=dynamics(1,'delayed')
        self.assertEqual(f(0,6,3),0)
        self.assertNotEqual(execute(f,0,[3,6]),0)
        routes=plan(f,0)
        self.assertEqual(len(routes),64)
        for g,seq in routes.items():
            self.assertEqual(execute(f,0,seq),g)
            self.assertEqual(len(seq),g.bit_count()+int(g!=0))
    def test_sparse(self):
        model=Model('table')
        model.learn([])
        self.assertEqual(plan(model,12),{12:()})
    def test_interaction(self):
        fn=dynamics(90,'interaction')
        m=Conditional('rule')
        m.learn([(s,p,0,fn(s,p,0)) for p in range(7) for s in range(64)])
        for s in range(64):
            for p in range(7): self.assertEqual(m(s,p,4),fn(s,p,4))
