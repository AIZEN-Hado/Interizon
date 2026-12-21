import tempfile
import unittest
from pathlib import Path
from snapshot84 import Clarified, submit, watermark

class ClarificationTest(unittest.TestCase):
    def test_evidence_replay(self):
        with tempfile.TemporaryDirectory() as folder:
            path=Path(folder)/'journal'
            db=Clarified(path)
            prior=db.write('Ada',1,'I hate tea.')
            candidate=db.write('Ada',2,'Maybe I like tea.')
            text='  Yes, I confirm that.  '
            revision=submit(db,'Ada',4,candidate,13,'tea',1,'confirm',None,
                            watermark(db,'Ada',4,candidate,13),raw=text,source='turn:37')
            withdrawn=db.write('Ada',6,'withdraw',revision)
            db.db.close()
            db=Clarified(path)
            try:
                old=('C',0,((candidate,13),(prior,7)),())
                new=('D',1,((candidate,13),),(revision,))
                self.assertEqual(db.view('Ada','tea',3,withdrawn),old)
                self.assertEqual(db.view('Ada','tea',5,candidate),old)
                self.assertEqual(db.view('Ada','tea',5,withdrawn),new)
                self.assertEqual(db.view('Ada','tea',7,withdrawn),old)
                self.assertEqual(db.db.execute('select raw,src from journal where id=?',
                                               (revision,)).fetchone(),(text,'turn:37'))
                self.assertEqual(db.clarification_history('Ada',candidate,13,7,withdrawn),[])
                self.assertEqual(db.clarification_history('Ada',candidate,13,5,withdrawn),[(revision,'confirm')])
            finally:
                db.db.close()
