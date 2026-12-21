import unittest,tempfile
from pathlib import Path
from confirm import Confirm
from bilateral import bilateral
from spans import spans
from branch import POS,NEG,U

class SpanTests(unittest.TestCase):
    def test_scope(self):
        for bad in ['Max and I love tea','I hate tea — just kidding','She wrote that I like tea']:
            self.assertIsNone(bilateral(bad,'Ada',1))
        for s,b in [('I like tea',POS),('I do not like tea',NEG),('I no longer like tea',NEG)]:
            self.assertEqual(bilateral(s,'Ada',1),(('pref','Ada','tea'),b))
    def test_boundaries(self):
        p,safe=spans('I like apples, bananas and pears','Ada')
        self.assertFalse(safe)
        self.assertLessEqual(len(p),3)
        self.assertIn((('pref','Ada','apples, bananas and pears'),POS),p)
    def test_restart(self):
        with tempfile.TemporaryDirectory() as d:
            p=str(Path(d)/'db')
            db=Confirm(p,'diverse')
            db.write_memory('I like tea','Ada',1,src='a')
            db.db.close()
            db=Confirm(p,'diverse')
            key=('pref','Ada','tea')
            db.write_memory('I love tea','Ben',2,src='b')
            self.assertEqual(db.query_memory(key)[0],U)
            db.write_memory('I love tea','Ada',3,src='c')
            self.assertEqual(db.query_memory(key)[0],POS)
            self.assertEqual(db.query_memory(key,known=2)[0],U)
            db.db.close()
