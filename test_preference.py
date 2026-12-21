import tempfile,unittest
from pathlib import Path
from preference import preference,PreferenceLedger
from branch import POS,NEG,BOTH,U
class PreferenceTests(unittest.TestCase):
    def test_reject(self):
        for s in ['I would love tea.', 'If I like tea, tell me.', 'I like tea if it is cold.',
                  'I used to like tea.', 'He says I love tea.', 'I said "I love tea."',
                  'I don’t dislike tea.', 'I don’t hate tea.', 'I love it.', 'Do I like tea?',
                  'We like tea.', 'They love tea.', 'I like tea?', 'I like tea. She likes coffee.',
                  'I like tea, he said.', 'I like tea unless hot.', 'I wish I loved tea.']:
            with self.subTest(s=s):self.assertIsNone(preference(s,'A',1))
        self.assertIsNone(preference('I like tea','A',1,NEG))
    def test_sign(self):
        for s,b in [('I really love tea.',POS),('I dislike tea.',NEG),('I don’t like tea!',NEG),
                    ('I do not enjoy tea.',NEG),('I no longer like tea.',NEG),('I hate tea.',NEG)]:
            with self.subTest(s=s):self.assertEqual(preference(s,'A',1),(('pref','A','tea'),b))
    def test_replay(self):
        with tempfile.TemporaryDirectory() as d:
            path=str(Path(d)/'test')
            db=PreferenceLedger(path)
            for who,t,s in [('A',5,'I hate tea'),('A',1,'I like tea'),('B',2,'I enjoy tea'),
                            ('A',6,'I hate tea'),('A',6,'I love tea')]:
                db.write_memory(s,who,t)
            db.db.close()
            db=PreferenceLedger(path)
            for who,t,b in [('A',0,U),('A',2,POS),('A',5,NEG),('A',6,BOTH),('B',6,POS)]:
                self.assertEqual(db.query_memory(('pref',who,'tea'),t)[0],b)
            db.db.close()

class VariantTests(unittest.TestCase):
    def test_incomplete(self):
        from preference import revised,clause
        for f in [revised,clause]:
            self.assertIsNone(f('Yeah, I love to.', 'a',1))
            self.assertIsNone(f('I would love to travel.', 'a',1))
            self.assertIsNone(f('She said I love dogs.', 'a',1))
            self.assertEqual(f('I do not like cats.', 'a',1),(('pref','a','cats'),NEG))
