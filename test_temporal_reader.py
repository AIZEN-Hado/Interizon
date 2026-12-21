from datetime import date,datetime
import unittest
from dates124 import dated,propose
from relative125 import relative
from numeric127 import compute

class TemporalReaderTests(unittest.TestCase):
    def test_relative_range_and_tie(self):
        anchor=date(2023,4,25)
        a=anchor.toordinal()
        self.assertEqual(dated('I fixed it on April 15th',anchor),{(a-10,a-10)})
        self.assertEqual(relative('I fixed it about two weeks ago',anchor),{(a-17,a-11)})
        q=('first','flute','trumpet')
        d={'A':datetime(2023,4,25),'B':datetime(2023,4,25)}
        rows=[('A','user: I fixed the flute about two weeks ago.'),
              ('B','user: I fixed the trumpet on April 12th.')]
        self.assertIsNone(propose(q,rows,d,extract=relative))
        rows[1]=('B','user: I fixed the trumpet on April 20th.')
        self.assertEqual(propose(q,rows,d,extract=relative)[0],0)

    def test_numeric_direction_and_currency(self):
        rows=[('a','user: Alba housing cost $30.'),('b','user: Bex rooms cost $42.')]
        self.assertIsNone(compute(('delta','alba housing','bex rooms'),rows))
        self.assertEqual(compute(('distance','alba housing','bex rooms'),rows)[0],12)
        rows[1]=('b','user: Bex rooms cost $42 CAD.')
        self.assertIsNone(compute(('distance','alba housing','bex rooms'),rows))
