import unittest
import numpy as np
from find import FEATURES,Memory,pack,split,tokens

BODY='''def {name}({arg}):
    """{doc}"""
    return {arg}
'''
def small():
    m=Memory()
    for p,n,a,d in(('net/retry.py','Retry.get_delay','response','Seconds to wait before the next attempt.'),
                   ('net/retry.py','Retry.reset','count','Forget earlier attempts.'),
                   ('net/session.py','Session.send','request','Send a request and follow redirects.'),
                   ('ui/table.py','render_table','rows','Draw rows as a table.'),
                   ('ui/table.py','pad_cell','cell','Pad one cell with spaces.')):
        m.add_function(p,n,BODY.format(name=n.split('.')[-1],arg=a,doc=d))
    m.add_commit('Draw wide glyphs without breaking columns',[('ui/table.py','pad_cell')])
    m.add_commit('Honour the server hint when waiting',[('net/retry.py','Retry.get_delay')])
    return m

class FindTest(unittest.TestCase):
    def test_words_split(self):
        self.assertEqual(split('getHTTPDelays_2'),('get','http','delay','2'))
    def test_finds_by_words_and_says_why(self):
        x=small().find('Table rows are drawn twice',400)[0]
        self.assertEqual((x.path,x.name),('ui/table.py','render_table'));self.assertIn('table',x.why)
    def test_past_task_reaches_code_that_shares_no_words(self):
        m=small();f=m.view().features('Emoji glyphs break columns')
        self.assertEqual(f[:,FEATURES.index('past_tasks')].argmax(),4);self.assertEqual(f[:,FEATURES.index('text')].max(),0)
        got={x.name:x.why for x in m.find('Emoji glyphs break columns',400)}
        self.assertIn('similar past task: "Draw wide glyphs',got['pad_cell'])
    def test_budget_is_never_exceeded(self):
        m=small()
        for b in range(0,140,3):
            got=m.find('retry delay table request',b);self.assertLessEqual(sum(x.tokens for x in got),b)
            self.assertTrue(all(x.tokens==tokens(x.source) for x in got));self.assertEqual(len({(x.path,x.name) for x in got}),len(got))
        r=np.random.default_rng(0)
        for _ in range(200):
            c=r.integers(1,500,50).astype(float);b=int(r.integers(0,2000));self.assertLessEqual(c[pack(r.random(50),c,b,r.random())].sum(),b)
    def test_later_code_and_commits_change_nothing(self):
        text='Table glyphs and retry delay, see render_table()';m=small();rows,past=sorted(m.current.values()),[1,0]
        before=m.view().find(text,90);scores=m.view().score(text,m.model['weights'])
        m.add_function('ui/table.py','render_table','def render_table(rows): return "glyphs retry delay"')
        m.add_function('ui/glyphs.py','render_table','def render_table(glyphs): return glyphs')
        m.add_commit(text,[('net/session.py','Session.send'),('ui/glyphs.py','render_table')])
        v=m.view(rows,past);self.assertTrue(np.array_equal(scores,v.score(text,m.model['weights'])));self.assertEqual(before,v.find(text,90))
        self.assertNotEqual(before,m.find(text,90))
    def test_new_version_supersedes_old(self):
        m=small();m.add_function('ui/table.py','pad_cell','def pad_cell(cell): return cell.ljust(8)')
        got=[x for x in m.find('pad_cell',400) if x.name=='pad_cell'];self.assertEqual(len(got),1);self.assertIn('ljust',got[0].source)
        m.remove_function('ui/table.py','pad_cell');self.assertFalse([x for x in m.find('pad_cell',400) if x.name=='pad_cell'])
    def test_empty(self):
        self.assertEqual(Memory().find('anything',100),[]);self.assertEqual(small().find('',0),[])
        m=Memory();m.add_function('a.py','f','def f(): pass');self.assertEqual(len(m.find('call f()',100)),1)

if __name__=='__main__': unittest.main()
