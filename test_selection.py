import tempfile
import unittest
from pathlib import Path
from clarify82 import Clarified
from bind89 import select,commit

class SelectionTest(unittest.TestCase):
    def test_binding_and_replay(self):
        with tempfile.TemporaryDirectory() as folder:
            path=Path(folder)/'journal'
            db=Clarified(path)
            try:
                old=db.write('Ada',1,'I hate tea.')
                claim=db.write('Ada',2,'Maybe I like tea.')
                for i in range(12):
                    db.write('Ada',3,f'Maybe I like item{i}.')
                selected=select(db,'Ada',5,'positive tea')
                self.assertEqual(selected.ref,(claim,13))
                current=db.write('Ada',4,'Maybe I hate tea.')
                revision=commit(db,selected,'confirm','Yes, I confirm that.','turn:20')
                # The newer opposite sign remains pending, but did not retarget the command.
                held=('C',0,((current,13),(claim,13)),(revision,))
                self.assertEqual(db.view('Ada','tea',5,revision),held)
                self.assertEqual(db.view('Ada','tea',3,revision),('C',0,((claim,13),(old,7)),()))
                db.db.close()
                db=Clarified(path)
                self.assertEqual(db.view('Ada','tea',5,revision),held)
                self.assertEqual(db.db.execute('select raw,src from journal where id=?',(revision,)).fetchone(),
                                 ('Yes, I confirm that.','turn:20'))
                self.assertEqual(db.clarification_history('Ada',claim,13,5,current),[])
                next_selection=select(db,'Ada',5,'negative tea')
                db.write('Ada',4,'Maybe I hate tea.')
                with self.assertRaisesRegex(ValueError,'Selection changed'):
                    commit(db,next_selection,'reject','Reject it.','turn:21')
            finally:
                db.db.close()
