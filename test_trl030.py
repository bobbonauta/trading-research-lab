import unittest
import numpy as np
from trl030 import play, START, qualifies


class EnergyTests(unittest.TestCase):
    def trade(self, times, mult=1):
        v=dict(trade_tick_size=.001,digits=3,trade_stops_level=0,trade_contract_size=100,
               volume_step=.01,volume_min=.01,volume_max=100,margin_ratio=.1)
        b=np.full(len(times),70.)
        raw=((START+np.array(times))*1000,b,b+.01)
        return play(raw,START,START+3600,1,.5,v,10000,mult)

    def test_roundtrip(self):
        for mult in (1,2):
            end,net,cost,risk=self.trade(range(0,3601,60),mult)
            self.assertAlmostEqual(cost,.02*9*mult)
            self.assertAlmostEqual(net,-cost)
            self.assertLessEqual(risk,10)

    def test_uncertain(self):
        end,net,cost,risk=self.trade([0,61,3600])
        self.assertIsNone(cost)
        self.assertLessEqual(net,-10)
        self.assertEqual(end,START+3600)

    def test_filter(self):
        row=dict(days=40,trades={"A":35,"B":37},net=200,pf=2,dd=.01,uncertain=0,
                 reasons={},concentration=.6,p=.01)
        self.assertTrue(qualifies(row,True))
        row["uncertain"]=1
        self.assertFalse(qualifies(row,True))
