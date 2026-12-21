import unittest
from rollout import loss
from collect_walk import walk
from diagnose import train
from random_rules import environment

class TestWalk(unittest.TestCase):
    def test_random(self):
        f=environment(4101)
        self.assertEqual(walk(f,4101,'random'),train(f,4101))

    def test_budget(self):
        for policy in ['random','current','guided','balanced']:
            calls=[]
            def count(s,p,a):
                calls.append((s,p,a))
                return s^p
            t=walk(count,311,policy)
            self.assertEqual(calls,[r[:3] for r in t])
            self.assertEqual(len(t),160)
            for a,b in zip(t,t[1:]):
                self.assertEqual(a[3],b[0])
                self.assertEqual(a[2],b[1])

    def test_rollout(self):
        t=[(0,6,0,1),(1,0,1,1),(1,1,2,1)]
        identity=lambda s,p,a:s
        self.assertEqual(loss(identity,t,1),1)
        self.assertEqual(loss(identity,t,6),3)
