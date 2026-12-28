import unittest
import numpy as np
from trl030 import play, START, qualifies


class EnergyTests(unittest.TestCase):
    def test_activity_break_requires_closed_contiguous_history(self):
        from trl030 import signals
        x=np.ones(25)
        r=np.rec.fromarrays([START+300*np.arange(25),70*x,71*x,69*x,70*x,10*x],
                            names="time,open,high,low,close,tick_volume")
        r.high[23]=r.close[23]=75
        r.tick_volume[23]=20
        self.assertEqual(list(signals("X",r,[],[],38)),
                         [(START+7200,"X",START+7500,-1,2.)])
        r.time[10:]+=300
        self.assertFalse(list(signals("X",r,[],[],38)))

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
