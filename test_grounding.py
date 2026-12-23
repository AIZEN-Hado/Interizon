import unittest

from grounding195 import replay
from transfer196 import ask_dialogue,canon,venue

def dialogue(*steps):
    out=[]
    for turn,step in enumerate(steps):
        if isinstance(step,dict):
            out.append(dict(kind='system',turn=turn,service='s',question=True,acts=['OFFER'],
                offers=[('OFFER',k,frozenset((v,))) for k,v in step.items()],
                mentioned={k:frozenset((v,)) for k,v in step.items()}))
        else:
            text,stated,gold=step
            wrap=lambda m:{k:frozenset((v,)) for k,v in m.items()}
            out.append(dict(kind='user',turn=turn,service='s',text=text,stated=wrap(stated),
                            mentioned=wrap(stated),gold=wrap(gold)))
    return dict(id='x',services=['s'],steps=out)

def final(d,arm,**kw):
    for _,memory,_ in replay(d,arm,**kw):
        pass
    return {k:next(iter(v)) for k,v in memory.items()}

yes=lambda rows:[float('yes' in r[0]) for r in rows]

class Grounding(unittest.TestCase):
    def test_proposal_is_not_memory_until_accepted(self):
        d=dialogue({'time':'6'},('hmm',{},{}))
        self.assertEqual(final(d,'grounded',score=yes),{})
        self.assertEqual(final(d,'latest_any'),{'time':'6'})
    def test_correction_beats_acceptance(self):
        d=dialogue({'time':'6','seats':'2'},('yes but 7',{'time':'7'},{'time':'7','seats':'2'}))
        self.assertEqual(final(d,'grounded',score=yes),{'time':'7','seats':'2'})
    def test_late_acceptance_needs_persistence(self):
        d=dialogue({'name':'a'},('address?',{},{}),{},('yes',{},{'name':'a'}))
        self.assertEqual(final(d,'grounded',score=yes),{'name':'a'})
        self.assertEqual(final(d,'grounded',score=yes,persist=False),{})
    def test_question_follows_answer_and_never_repeats(self):
        d=dialogue({'x-name':'a'},('great, thanks',{},{}),{'x-name':'a'},('ok',{},{}))
        self.assertEqual(ask_dialogue(d,venue,lambda p:p>.25)[-3:],[0,0,1])
        good=dialogue({'x-name':'a'},('great',{},{'x-name':'a'}))
        self.assertEqual(ask_dialogue(good,venue,lambda p:p>.25)[:3],[1,1,0])
    def test_spelling_variants_share_a_value(self):
        self.assertEqual(canon('The Guest Houses'),canon('guesthouse'))
        self.assertEqual(canon('centre of town'),'centre')
        self.assertNotEqual(canon('9:15'),canon('19:15'))

if __name__=='__main__':
    unittest.main()
