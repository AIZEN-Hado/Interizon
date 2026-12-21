import unittest

from instruction130 import decode, execute, fixture
from grounding131 import checked

class InstructionTests(unittest.TestCase):
    def test_witness_cutoff_and_actor(self):
        case=dict(operation='days',actor='Mina',keys=['Rug','Lamp'],
                  asof='2023-06-15',records=[
            (1,'2023-06-04','Mina completed Rug'),
            (2,'2023-06-12','Mina completed Lamp'),
            (3,'2023-06-16','Mina completed Lamp'),
            (4,'2023-06-12','Iris completed Lamp'),
        ])
        self.assertEqual(execute(case,{'operation':'days','refs':[1,2]}),'8')
        for refs in ([1,3],[1,4],[2,1],[True,2]):
            self.assertIsNone(execute(case,{'operation':'days','refs':refs}))

    def test_quote_inspection(self):
        source=[('A','user: My current project uses teal buttons.')]
        self.assertEqual(checked(dict(answer='teal',ref=1,quote='uses teal buttons.'),source),('teal','A'))
        self.assertEqual(checked(dict(answer='red',ref=1,quote='uses red buttons.'),source),('',None))
        self.assertEqual(checked(dict(answer='teal',ref=True,quote='uses teal buttons.'),source),('',None))
        self.assertIsNone(decode('{invalid'))

    def test_frozen_generation(self):
        self.assertEqual(list(fixture()),list(fixture()))
        self.assertEqual(len(list(fixture())),24)
