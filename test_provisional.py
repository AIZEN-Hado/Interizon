import unittest
from provisional import Store
class History(unittest.TestCase):
    def setUp(self):
        self.db=Store(':memory:','intersect')
    def tearDown(self):
        self.db.db.close()
    def test_visibility(self):
        a=self.db.add('Ada',2,'a','I hate tea')
        b=self.db.add('Ada',3,'b','I like Tea — forget that')
        self.assertEqual(self.db.read('Ada','tea',4,b),('D',2,a))
        e=self.db.evidence('Ada','tea',4,b)[0]
        self.assertEqual((e['surface'],e['tier'],e['source']),('Tea','P','b'))
        self.assertEqual(len(self.db.evidence('Ada','tea',4,a)),1)
        self.assertFalse(self.db.evidence('Bob','tea',4,b))
    def test_retraction(self):
        i=self.db.add('Ada',2,'a','I like tea')
        with self.assertRaises(ValueError):self.db.add('Ben',4,'b','withdraw',i)
        j=self.db.add('Ada',4,'b','withdraw',i)
        self.assertEqual(self.db.read('Ada','tea',4,j)[0],'U')
        self.assertEqual(self.db.read('Ada','tea',3,j)[2],i)
        self.assertEqual(self.db.read('Ada','tea',4,i)[2],i)
