import unittest,random
from branch import Ledger,pack_snapshot,unpack_snapshot
from learned import Roles
from eval_grounding import dataset

class MemoryTests(unittest.TestCase):
    def setUp(self):
        self.db=Ledger()
        self.addCleanup(self.db.db.close)

    def test_temporal(self):
        k=("pref","ada","x1")
        for t,v in [(3,"likes"),(1,"hates"),(3,"hates")]:
            self.db.write_memory(f"ada {v} x1","ada",t)
        self.assertEqual(self.db.query_memory(k,2)[0],2)
        self.assertEqual(self.db.query_memory(k,3,2)[0],1)
        self.assertEqual(self.db.query_memory(k,3)[0],3)
        self.assertEqual(self.db.group("ada"),(63,0,0,1))

    def test_roundtrip(self):
        rng=random.Random(23)
        for t in range(256):
            j=rng.randrange(64)
            self.db.write_memory("ada "+rng.choice(["likes","hates"])+f" x{j}","ada",t//4)
            packed=pack_snapshot(self.db,"ada")
            self.assertLessEqual(len(packed),17)
            self.assertEqual(unpack_snapshot(packed,6),
                [self.db.query_memory(("pref","ada",f"x{k}"))[0] for k in range(64)])

    def test_conservative(self):
        parse=Roles(False).parse
        self.assertIsNone(parse("ada trailed ben"))
        self.assertEqual(parse("ada didn’t help ben"),("help","ada","ben",False))
        self.assertEqual(parse("ben got praised by ada"),("praise","ada","ben",True))
        self.assertEqual(parse("ben was praised by ada"),("praise","ada","ben",True))

    def test_size(self):
        rows=list(dataset())
        self.assertEqual(len(rows),1000)
        self.assertEqual(len({g[0] for _,_,g in rows}),20)
