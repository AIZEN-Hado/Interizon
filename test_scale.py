import unittest
import tempfile
from pathlib import Path
import numpy as np
from mdl import encode,decode,SIZES,estimate
from sql_compare import run

class ScaleTests(unittest.TestCase):
    def test_all_modes(self):
        rng=np.random.default_rng(53)
        order=rng.permutation(128)
        for x in (rng.integers(0,4,(8,128)),rng.integers(1,3,(8,128)),
                  np.zeros((8,128),dtype=int), np.full((8,128),3)):
            for b in SIZES:
                for perm in (None,order):
                    payload=encode(x,b,perm)
                    np.testing.assert_array_equal(decode(payload,x.shape),x)
                    predicted=estimate(x,b) if perm is None else estimate(x[:,perm],b)+512
                    self.assertEqual(len(payload),predicted)

    def test_sql(self):
        with tempfile.TemporaryDirectory() as folder:
            for mode in ('branch','cached','python_cache','scan'):
                out=run(2580,mode,str(Path(folder)/mode))
                self.assertEqual(out['checks'],10000)
