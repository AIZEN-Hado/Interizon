import json,unittest
from pathlib import Path

import numpy as np

from confirm205 import readable
from decay204 import inside
from engine204 import NAMES,Dictionary,canon,table

def row(old,new,*items):
    return dict(repo='r',function='f',old=old,new=new,a=canon(old),b=canon(new),same=False,touches=1,days=60,
                items=[('statement','statement',s,alive) for s,alive in items])

class Decay(unittest.TestCase):
    def test_annotations_and_private_names_are_cosmetic(self):
        self.assertEqual(canon('def f(a):\n    x = a\n    return x\n'),
                         canon('def f(a: int) -> int:\n    y = a\n    return y\n'))

    def test_a_new_default_is_a_real_change(self):
        self.assertNotEqual(canon('def f(a=1):\n    return a\n'),canon('def f(a=2):\n    return a\n'))

    def test_removed_parameter_hits_only_its_own_sentence(self):
        r=row('def f(path, limit):\n    check(limit)\n    return load(path)\n',
              'def f(path):\n    return load(path)\n',('limit caps the count',False),('path is loaded',True))
        X,dead,_=table([r],Dictionary([r]))
        gone=X[:,NAMES.index('any_gone')]
        self.assertEqual(list(gone),[1.0,0.0])
        self.assertEqual([bool(d) for d in dead],[True,False])

    def test_inside_change_gives_half_to_ties(self):
        d=dict(change=np.array(['a','a','b','b']),dead=np.array([True,False,True,False]))
        self.assertEqual(list(inside(d,np.array([.5,.5,.9,.1]),np.ones(4,bool))),[.5,1.0])

    def test_verdict_files_match_their_samples(self):
        for v,k in (('judged204.json','judge204_key.json'),('judged205.json','judge205_key.json')):
            v,k=(json.loads(Path(__file__).with_name(x).read_text()) for x in (v,k))
            self.assertEqual(v['n'],len(k))
            self.assertFalse(set(map(int,v['false']))&set(v['unclear']))

    def test_code_examples_are_not_judged(self):
        self.assertFalse(readable('Example: use it like this today'))
        self.assertTrue(readable('Return the current value of x'))

if __name__=='__main__':
    unittest.main()
