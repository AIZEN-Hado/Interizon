import json
import random
import subprocess
import tempfile
from pathlib import Path
import unittest

import numpy as np

import mine209
import worth209
from worth import LearnedWorth,Worth

def history(n,seed,names=60):
    """A made-up project: some functions are edited far more often than others; files get renamed, functions deleted."""
    r=random.Random(seed);folder='app';out=[]
    for t in range(n):
        moved=[]
        if t==n//2: moved=[(f'app/m{f}.py',f'lib/m{f}.py') for f in range(5)];folder='lib'
        picks=sorted({min(int(r.expovariate(.1)),names-1) for _ in range(r.choice([1,1,2,4]))})
        key=lambda i:f'{folder}/m{i%5}.py::C.f{i}'
        edited={key(i):[5+(i*7+t)%90,int(r.random()<.1)] for i in picks}
        if t%97==0: edited={key(i):[8,0] for i in range(names)}           # a mass reformatting
        gone=[key(r.randrange(names))] if t%31==0 else []
        gone=[g for g in gone if g not in edited]
        out.append(dict(author=r.choice('abc'),time=1_000_000+t*3600,text=r.choice(['fix crash','add option','docs']),edited=edited,gone=gone,
                        moved=moved,sizes={f'{folder}/m{f}.py':300+t for f in range(5)},spread={f'f{r.randrange(names)}':1}))
    return out

class RuleTests(unittest.TestCase):
    def test_frequent_recent_and_long_functions_win(self):
        w=Worth()
        for _ in range(5): w.commit({'a.py::often':20})
        w.commit({'a.py::once':20,'a.py::long':200})
        self.assertGreater(w.score('a.py::often'),w.score('a.py::once'))
        self.assertGreater(w.score('a.py::long'),w.score('a.py::once'))
        for _ in range(4000): w.commit({'b.py::new':20})
        self.assertGreater(w.score('b.py::new'),w.score('a.py::often'))

    def test_room_is_respected(self):
        w=Worth();w.commit({f'a.py::f{i}':10+i for i in range(40)})
        self.assertEqual(len(w.keep(.10)),4);self.assertEqual(len(w.keep(7)),7)
        self.assertEqual(w.keep(1)[0],'a.py::f39')
        self.assertLessEqual(sum(w.items[k][2] for k in w.keep(lines=100)),100)
        with self.assertRaises(ValueError): w.keep()

    def test_deleted_renamed_and_mass_edits(self):
        w=Worth();w.commit({'a.py::f':10,'a.py::g':10})
        w.commit({'b.py::f':12},gone=['b.py::g'],moved=[('a.py','b.py')])
        self.assertEqual(w.keep(1.0),['b.py::f']);self.assertGreater(w.items['b.py::f'][0],1.9)
        before=w.items['b.py::f'][0];w.commit({f'b.py::{n}':9 for n in ['f',*range(60)]})
        self.assertEqual(w.items['b.py::f'][0],before);self.assertEqual(w.items['b.py::f'][2],9)

    def test_saved_and_loaded_state_is_the_same(self):
        w=Worth()
        for c in history(300,1): w.commit({k:v[0] for k,v in c['edited'].items()},c['gone'],c['moved'])
        w.commit({'x.py::tiny':1,'x.py::huge':900})
        order=w.keep(lines=10**6);self.assertLess(order.index('x.py::tiny'),order.index('x.py::huge'))
        self.assertEqual(Worth.load(w.dump()).keep(.25),w.keep(.25))

class ExperimentTests(unittest.TestCase):
    def test_no_future_leaks_into_features(self):
        """Two histories that agree up to commit 400 and differ completely afterwards give identical features and picks at 200 and 400."""
        a=history(1000,1);b=a[:400]+history(1000,2)[400:]
        x,_=worth209.replay(a);y,_=worth209.replay(b)
        self.assertEqual([s[0] for s in x],[200,400,600,800])
        rules={**worth209.SIMPLE,'learned':worth209.learned(dict(weights=np.linspace(-1,1,len(worth209.FEATURES)).tolist()))}
        for s,o in zip(x[:2],y[:2]):
            np.testing.assert_array_equal(s[1],o[1]);np.testing.assert_array_equal(s[2],o[2])
            for rule in rules.values(): np.testing.assert_array_equal(rule(s[2],s[0]),rule(o[2],o[0]))
        self.assertFalse(np.array_equal(x[1][3],y[1][3]))                 # the labels do differ
        self.assertFalse(x[2][2].shape==y[2][2].shape and np.array_equal(x[2][2],y[2][2]))

    def test_module_and_experiment_agree(self):
        """The rule shipped in worth.py scores exactly as the rule measured in the experiment."""
        past=history(600,3);shots,_=worth209.replay(past,horizon=0);w=Worth()
        for t,c in enumerate(past,1):
            w.commit({k:v[0] for k,v in c['edited'].items()},c['gone'],c['moved'])
            for at,live,X,_ in shots:
                if at==t:
                    mine=sorted(w.score(k) for k in w.keep(1.0));theirs=sorted(worth209.shipped(X,at))
                    np.testing.assert_allclose(mine,theirs,atol=1e-5)

    def test_learned_module_and_experiment_agree(self):
        rule=worth209.learned(json.loads((Path(worth209.__file__).parent/'model209.json').read_text()));past=history(600,4)
        shots={s[0]:s for s in worth209.replay(past,horizon=0)[0]};w=LearnedWorth()
        for t,c in enumerate(past,1):
            w.commit(c)
            if t==300: w=LearnedWorth.load(w.dump())
            if t in shots:
                at,live,X,_=shots[t]
                np.testing.assert_allclose(sorted(w.scores().values()),sorted(rule(X,at)),atol=1e-4)
                self.assertEqual(len(w.keep(.10)),-(-len(live)//10))

    def test_functions_are_found_and_matched_to_edits(self):
        text='import x\n\nclass A:\n    @p\n    def f(\n        self,\n    ):\n        def inner(): pass\n        return 1\n\n    def g(self): return 2\n\ndef h():\n    """doc\n    """\n    return 3\nX = 1\n'
        self.assertEqual(sorted(mine209.spans(text)),[('A.f',4,9),('A.g',11,11),('h',13,16)])
        self.assertEqual(mine209.hit(mine209.spans(text),[(8,8),(17,17)]),{'A.f'})

    def test_mining_a_real_repository(self):
        with tempfile.TemporaryDirectory() as d:
            git=lambda *a:subprocess.run(['git','-C',d,'-c','user.name=a','-c','user.email=a@b','-c','commit.gpgsign=false',*a],check=True,capture_output=True,text=True).stdout
            git('init','-q');p=Path(d)
            body='def f():\n    return 1\n\ndef g():\n    a = 1\n    b = 2\n    return a + b\n'
            (p/'m.py').write_text(body);(p/'test_m.py').write_text('def test(): pass\n');git('add','.');git('commit','-qm','one')
            (p/'m.py').write_text(body.replace('return 1','return 5'));git('commit','-qam','two')
            git('mv','m.py','n.py');git('commit','-qm','three')
            (p/'n.py').write_text(body.replace('return 1','return 5').split('def g')[0]);git('commit','-qam','four')
            c=list(mine209.mine(d,git('rev-parse','HEAD').strip()))
            names={};first,last=git('rev-parse','HEAD~2').strip(),git('rev-parse','HEAD').strip()
            self.assertEqual(c,list(mine209.mine(d,first,names))+list(mine209.mine(d,f'{first}..{last}',names)))
        self.assertEqual([sorted(x['edited']) for x in c],[['m.py::f','m.py::g'],['m.py::f'],[],[]])
        self.assertEqual(c[2]['moved'],[('m.py','n.py')]);self.assertEqual(c[3]['gone'],['n.py::g'])

if __name__=='__main__': unittest.main()
