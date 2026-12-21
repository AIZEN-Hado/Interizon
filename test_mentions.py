import unittest
import tempfile
from pathlib import Path
from pending81 import cautious
from mentions78 import Journal

class MentionTest(unittest.TestCase):
    def test_conflict_source_spans(self):
        with tempfile.TemporaryDirectory() as folder:
            path=Path(folder)/'log'
            db=Journal(path,cautious)
            first=db.write('Ada',1,'I hate rice.')
            second=db.write('Ada',4,'Actually, I like rice.')
            with self.assertRaises(ValueError):
                db.write('Ben',5,'withdraw',second)
            end=db.write('Ada',6,'withdraw',second)
            db.db.close()
            db=Journal(path,cautious)
            try:
                refs=((second,17),(first,7))
                self.assertEqual(db.current('Ada','rice',5,end,'isolated'),('C',0,refs))
                self.assertEqual(db.current('Ada','rice',7,second,'isolated'),('C',0,refs))
                for event,lo in refs:
                    raw=db.db.execute('select raw from journal where id=?',(event,)).fetchone()[0]
                    self.assertEqual(raw[lo:lo+4],'rice')
                self.assertEqual(db.current('Ada','rice',7,end,'isolated'),('D',2,((first,7),)))
            finally:
                db.db.close()
