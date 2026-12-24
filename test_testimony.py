import unittest

import numpy as np

import field206
from blame206 import blocks,changes,ties
from eval206 import plain,quiet
from vouch206 import found,order_static

def store(dead,links,edits):
    M=np.array([m for m,_ in links],int);H=np.array([h for _,h in links],int);X=np.zeros((len(links),17));X[:,0]=1
    return dict(n=len(dead),dead=np.array(dead,bool),M=M,H=H,X=X,files=['f']*edits,funcs=[f'g{i}' for i in range(edits)],name='x')

class Testimony(unittest.TestCase):
    def test_a_broken_memory_raises_those_sharing_its_edit(self):
        # 0-3 share edit 0 and are broken; 4-19 ran other edits and are intact
        p=store([1]*4+[0]*16,[(i,0) for i in range(4)]+[(i,1+i%4) for i in range(4,20)],5)
        prior=np.full(20,.05);prior[0]=.2
        order,_=field206.run(p,prior)
        self.assertEqual(sorted(order[:4]),[0,1,2,3])

    def test_rare_edits_outrank_common_ones(self):
        p=store([1,0,0,0],[(0,0),(1,1),(2,1),(3,1)],2)
        self.assertEqual(int(np.argmax(plain(p)['rarest edits ran'])),0)

    def test_found_counts_the_share_of_broken(self):
        p=store([1,0,0,0,0,0,0,0,0,1],[],0)
        got=found(p,np.arange(10))
        self.assertEqual(got[2],.5)
        self.assertEqual(got[-1],1.)

    def test_quiet_rule_stops_after_a_fifth_without_a_find(self):
        p=store([1]+[0]*99,[],0)
        self.assertEqual(quiet(p,np.arange(100)),(21,1))

    def test_inserted_line_is_tied_to_the_line_before_it(self):
        where,old,new=next(blocks(['a','b'],['a','x','b'],10))
        self.assertEqual((where,old,new),({10},[],['x']))

    def test_only_meaningful_edits_are_tied_to_memories_that_ran_them(self):
        import tempfile
        from pathlib import Path
        with tempfile.TemporaryDirectory() as t:
            for d,body in (('a','def f(x):\n    return x+1\ndef g(x):\n    return x\n'),('b','def f(x):\n    return x+2\ndef g(x):\n    # note\n    return x\n')):
                (Path(t)/d).mkdir();(Path(t)/d/'m.py').write_text(body)
            e=changes(Path(t)/'a',Path(t)/'b',{'m.py'})
        self.assertEqual([c['function'] for c in e],['f'])
        self.assertEqual(ties([dict(lines={'m.py':[2]}),dict(lines={'m.py':[4]})],e),[[(0,0)],[]])

if __name__=='__main__':
    unittest.main()
