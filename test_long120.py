import unittest
from long120 import candidates, partition
from reader121 import outcome

class LongMemoryTests(unittest.TestCase):
    def test_temporal_visibility(self):
        case=dict(question='Where did Mina go?',
                  question_date='2023/04/10 (Mon) 17:50',
                  haystack_session_ids=['before','same','future'],
                  haystack_dates=['2023/04/10 (Mon) 17:49','2023/04/10 (Mon) 17:50',
                                  '2023/04/10 (Mon) 17:51'],
                  haystack_sessions=[[{'role':'user','content':'Mina went north.'}],
                                     [{'role':'user','content':'Mina went west.'}],
                                     [{'role':'user','content':'Mina went south.'}]])
        self.assertEqual([r[0] for r in candidates(case)],['before','same'])

    def test_abstention_and_partition(self):
        self.assertEqual(outcome('north',3,4,None,True)['exact'],1)
        self.assertEqual(outcome('north',4,4,None,True)['answered_unknown'],1)
        examples=[{'question_id':str(i)} for i in range(200)]
        groups=partition(examples)
        self.assertEqual(groups,partition(list(reversed(examples))))
        self.assertFalse({x['question_id'] for x in groups['dev']} &
                         {x['question_id'] for x in groups['test']})
