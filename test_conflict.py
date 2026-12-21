import unittest
from binding58 import Bound,dedup
from conflict55 import resolve
class TestConflict(unittest.TestCase):
    def test_both_clocks(self):
        db=Bound(':memory:','provisional')
        try:
            p=db.add('A',1,'s','I like tea')
            q=db.add('A',4,'s2','I hate tea — strange ending')
            r=db.add('A',2,'s3','I love tea')
            w=db.add('A',6,'s4','withdraw',q)
            def read(t,n):return resolve(db.evidence('A','tea',t,n),dedup)
            self.assertEqual(read(5,q),('C',0,(q,p)))
            self.assertEqual(read(5,w),('C',0,(q,r)))
            self.assertEqual(read(6,w),('D',1,(r,)))
            self.assertEqual(read(3,r),('D',1,(r,)))
            self.assertFalse(db.evidence('B','tea',6,w))
        finally:db.db.close()
    def test_span(self):
        db=Bound(':memory:','provisional')
        try:
            s='About tea, I love tea — because it helps (tea)'
            q=db.add('A',1,'s',s)
            self.assertEqual(db.evidence('A','tea',1,q)[0]['span'][0],s.index('tea',s.index('love')))
        finally:db.db.close()
