import unittest

from channel200 import play
from grounding195 import replay
from memory198 import MemoryReader,stem
from readback199 import clock,parse
from study202 import counts,judge,times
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
    def test_reader_may_look_up_other_domains_only(self):
        reader=MemoryReader.__new__(MemoryReader)
        reader.forms,reader.memory,reader.lexicon=True,True,{}
        step=dict(text='a taxi from the hotel',service='taxi',turn=4)
        known={'hotel-name':('acorn',2,'user'),'taxi-destination':('museum',2,'user'),'hotel-area':('north',2,'user')}
        found={(k,v) for k,v,_ in reader.candidates(step,None,dict(requests={}),known)}
        self.assertEqual(found,{('taxi-departure','acorn'),('taxi-destination','acorn')})
        self.assertEqual([stem(w) for w in ('southern','museums','moderately','class')],['south','museum','moderate','class'])
    def test_a_yes_is_weaker_than_an_independent_answer(self):
        wrong=dialogue({'x-name':'a'},('great',{},{}))
        run=lambda d,policy,catch=0,repeat=0,echo=0:play(d,venue,policy,catch,repeat,echo,0,.25)[1:4]
        self.assertEqual(run(wrong,'confirm'),[0,1,0])
        self.assertEqual(run(wrong,'open'),[0,1,0])
        self.assertEqual(run(wrong,'agree'),[1,0,0])
        self.assertEqual(run(wrong,'agree',echo=1),[0,1,0])
        right=dialogue({'x-name':'a'},('great',{},{'x-name':'a'}))
        self.assertEqual(run(right,'agree',repeat=1),[1,0,0])
        other=dialogue({'x-name':'a'},('great',{},{'x-name':'b'}))
        self.assertEqual(run(other,'agree',repeat=1),[0,0,1])
        self.assertEqual(run(other,'open',repeat=1),[1,0,0])
    def test_spoken_times_and_counts(self):
        self.assertEqual(clock('7:30 p.m.'),clock('at 7:30pm'))
        self.assertEqual(parse('num.tickets','Two tickets'),2)
        self.assertIsNone(parse('time.start','7:10pm or 9pm'))
    def test_repeating_oneself_is_not_a_second_origin(self):
        other=dialogue({'x-name':'a'},('great',{},{'x-name':'b'}))
        run=lambda d,policy,repeat,same:play(d,venue,policy,0,repeat,0,0,.25,same)[1:4]
        self.assertEqual(run(other,'recheck',0,1),[0,1,0])
        self.assertEqual(run(other,'strict',0,1),[0,0,1])
        self.assertEqual(run(other,'recheck',1,1),[1,0,0])
        self.assertEqual(play(other,venue,'strict',0,1,0,0,.25,1)[-1],2)
    def test_volunteer_answers(self):
        first='table at Luma friday 7:30 pm for four people'
        row=lambda form,held,kind,reply:judge([0,form,held,kind,reply,900,first])
        self.assertTrue(row('c','w','t','yes')['stored'])
        self.assertFalse(row('c','w','t','it was 7:30')['stored'])
        self.assertFalse(row('c','w','c','No, four')['stored'])
        self.assertTrue(row('c','r','c','yep no problem')['stored'])
        self.assertFalse(row('o','w','t','7.30 pm')['stored'])
        self.assertTrue(row('o','r','c','4 people, 7:30pm')['stored'])
        self.assertIsNone(judge([0,'c','w','t','yes',900,'a table please']))
        self.assertEqual((times('four at 7:30'),counts('4 at 7:30 pm')),({450},{4}))

if __name__=='__main__':
    unittest.main()
