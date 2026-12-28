import unittest

import numpy as np

from trl022 import H, prepare, signal, replay, metrics, exposure024
from backtest import ForexTick


class AdaptiveTests(unittest.TestCase):
    def test_exp024_sizing_and_abstention(self):
        def size(step, spread=3):
            bid = 1.1
            tick = ForexTick(None, bid, bid+spread/100000, True)
            return exposure024(110000+np.arange(-5, 1)*step, tick)
        self.assertEqual(size(40), (4000, None))
        self.assertEqual(size(-40), (4000, None))
        self.assertEqual(size(39), (4000, "volatility"))
        self.assertEqual(size(40, 4), (4000, "entry_spread"))
        self.assertEqual(size(200), (2000, None))
        self.assertEqual(size(500), (0, "risk"))

    def test_exp024_control_trades_when_filtered_out(self):
        out = replay([(4, self.sample())], filtered=True)
        self.assertFalse(out["books"]["adaptive"])
        self.assertAlmostEqual(out["books"]["follow"][0]["net"], -.52)
        self.assertAlmostEqual(out["books"]["follow_stress"][0]["net"], -1.04)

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
