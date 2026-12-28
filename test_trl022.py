import unittest

import numpy as np

from trl022 import H, prepare, signal, replay, metrics


class AdaptiveTests(unittest.TestCase):
    def test_direction(self):
        self.assertEqual(signal([1, 2, 3, 4, 5, 6]), ("BUY", True))
        self.assertEqual(signal([6, 1, 6, 1, 6, 5]), ("SELL", False))
        self.assertIsNone(signal([1, 2, 1, 2, 1, 1]))

    def sample(self):
        x = np.arange(8*H, 15*H+1, 60000)
        b = 1.1 + (x // H)*.0001
        return np.rec.fromarrays([x, b.round(5), (b+.0001).round(5)], names="time_msc,bid,ask")

    def test_ties_and_gaps(self):
        r = self.sample()
        self.assertEqual(prepare(0, np.delete(r, 1)), "history")
        with self.assertRaises(ValueError):
            prepare(0, np.delete(r, -3))
        tied = np.insert(r, 360, r[360])
        tied["bid"][360] -= .0002
        self.assertEqual(prepare(0, tied), "spread")

    def test_costs(self):
        books = replay([(4, self.sample())])["books"]
        self.assertAlmostEqual(metrics(books["adaptive"])["net"], -.13)
        self.assertAlmostEqual(metrics(books["adaptive_stress"])["net"], -.26)
