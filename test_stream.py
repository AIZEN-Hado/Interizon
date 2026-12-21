import tempfile,unittest
from pathlib import Path
import numpy as np
from branch import Ledger
from checkpoints import Checkpoints,read_checkpoints
from stream import POLICIES,stream
from adaptive import Archive,restore

class StreamTests(unittest.TestCase):
    def test_unaligned(self):
        x=np.random.default_rng(6).integers(0,4,(21,57),dtype=np.uint8)
        frames=[x,x.copy(),x%2+1,x%2+1,x]
        for policy in POLICIES:
            archive=Archive(x.shape,policy)
            for frame in frames: archive.append(frame)
            for a,b in zip(frames,restore(bytes(archive.data)),strict=True):
                np.testing.assert_array_equal(a,b)
            with self.assertRaises(ValueError): list(restore(archive.data[:-1]))

    def test_history(self):
        with tempfile.TemporaryDirectory() as d:
            db=Ledger(str(Path(d)/"events"),3)
            self.addCleanup(db.db.close)
            snapshots=Checkpoints(["ada","ben"],3)
            for verb,t in [("likes",5),("hates",3),("hates",5),("hates",6)]:
                db.write_memory(f"ada {verb} x2","ada",t)
                snapshots.capture(db)
            path=Path(d)/"archive"
            snapshots.save(path)
            for i,(stamp,rows) in enumerate(read_checkpoints(path),1):
                self.assertEqual(stamp,i)
                self.assertEqual(rows["ada"][2],db.query_memory(("pref","ada","x2"),known=i)[0])
                self.assertFalse(rows["ben"].any())

    def test_restructure(self):
        frames=list(stream("split_merge",101))
        a=Archive(frames[0].shape,"hybrid")
        for x in frames: a.append(x)
        self.assertEqual([a.stats[j]["groups"] for j in (0,4,8)],[16,32,8])
        for x,y in zip(frames,restore(a.data),strict=True):
            np.testing.assert_array_equal(x,y)
