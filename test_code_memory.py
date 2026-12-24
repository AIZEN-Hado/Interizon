import unittest

from code_memory import CodeMemory,rare_edits

class CodeMemoryTiers(unittest.TestCase):
    def setUp(self):
        self.m=CodeMemory()
        for k in 'abcd': self.m.observe(k,[k],0,{'f.py':[1]})

    def link(self,ties):
        return lambda release,traces:{k:ties.get(k,[]) for k in traces}

    def test_an_edit_only_one_memory_ran_is_most_doubtful(self):
        self.m.upgrade(self.link({'a':[(0,0)],'b':[(1,0)],'c':[(1,0)],'d':[]}))
        found,check=self.m.session(['d','c','a'],1)
        self.assertEqual(check,['a'])
        self.assertEqual([found[k]['doubt'] for k in 'acd'],[1.,.5,0.])

    def test_recheck_supersedes_but_keeps_history(self):
        self.m.upgrade(self.link({'a':[(0,0)]}))
        self.assertEqual(self.m.observe('a',['new'],1,{'f.py':[2]}),'changed')
        found,_=self.m.session(['a'],0)
        self.assertEqual((found['a']['answer'],found['a']['confirmed'],found['a']['doubt']),(['new'],1,0.))
        self.assertEqual([h['kind'] for h in self.m.history('a')],['new','changed'])

    def test_confirmation_clears_doubt(self):
        self.m.upgrade(self.link({'a':[(0,0)]}))
        self.assertEqual(self.m.observe('a',['a'],1,{}),'confirmed')
        self.assertEqual(self.m.session(['a'],1)[0]['a']['doubt'],0.)

    def test_a_small_recently_confirmed_group_is_not_overrated(self):
        # one of 100 memories confirmed alone: its edit is scaled to the store
        self.assertAlmostEqual(rare_edits({'a':[(0,0)]},['a'],100)['a'],.01)

    def test_retired_memories_are_not_offered(self):
        self.m.retire(['a'])
        found,_=self.m.session(['a','b'],2)
        self.assertEqual(sorted(found),['b'])
        self.assertEqual(len(self.m.history('a')),1)

    def test_an_older_release_cannot_overwrite(self):
        self.m.observe('a',['x'],3,{})
        with self.assertRaises(ValueError): self.m.observe('a',['y'],2,{})

if __name__=='__main__':
    unittest.main()
