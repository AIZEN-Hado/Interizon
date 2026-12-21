import unittest
from decision import Loss, decide, posterior


class DecisionTests(unittest.TestCase):
    def test_extremes_and_ambiguity(self):
        self.assertEqual(decide(0)[0], "keep")
        self.assertEqual(decide(1)[0], "commit")
        self.assertEqual(decide(.5)[0], "defer")

    def test_value_of_information(self):
        signal = (1, 0)
        self.assertEqual(decide(.5, signal=signal)[0], "read")
        self.assertEqual(decide(.5, signal=(.5, .5))[0], "defer")
        self.assertEqual(decide(.5, Loss(read=2), signal)[0], "defer")
        self.assertEqual(posterior(.5, *signal), (1, .5))

    def test_nan_and_invalid_costs(self):
        with self.assertRaises(ValueError):
            decide(float("nan"))
        with self.assertRaises(ValueError):
            Loss(read=-1)
