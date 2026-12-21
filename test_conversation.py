import unittest,tempfile
from pathlib import Path
import numpy as np
from conversation import evaluate,spread,scores
from conv_stats import complete

class DialogueTests(unittest.TestCase):
    def test_journal_and_exclusions(self):
        conv={f'session_{i}':[dict(text=t,speaker='ada',dia_id=f'D{i}:1')]
              for i,t in enumerate(['ada likes tea','I am travelling today'],1)}
        qa=[dict(question='ada tea?',category=c,evidence=e) for c,e in
            [(1,['D1:1','D2:1']),(5,['D1:1']),(3,[]),(2,['D3:1'])]]
        with tempfile.TemporaryDirectory() as d:
            result=evaluate(dict(conversation=conv,qa=qa,sample_id='x'),Path(d)/'log')
        self.assertEqual(result['counts'],dict(turns=2,pending=1,adversarial=1,unscorable=2))
        row,=result['rows']
        self.assertEqual(row['sessions'],2)
        self.assertTrue(complete(row,'context'))
        self.assertFalse(complete(dict(size=2,hits={'word':[1,6]}),'word'))
    def test_boundary(self):
        records=[('apple','a',1,'D1:1'),('pear','b',2,'D2:1')]
        s=dict(scores(records,['apple']))
        np.testing.assert_array_equal(s['speaker'],s['context'])
    def test_discount(self):
        out=spread(np.array([[1.,.9,.6]]),np.array([1,1,2]))
        self.assertEqual(out.tolist(),[[10,8,9]])
