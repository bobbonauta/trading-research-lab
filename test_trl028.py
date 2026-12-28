import unittest
import numpy as np
from trl028 import state, learn, allowed
from trl028_report import sign, eligible


class WalkTests(unittest.TestCase):
    def test_scheduled_break_and_partial_open(self):
        from trl028 import session_windows
        h=3600
        start=int(np.datetime64("2023-01-02T01","s").astype(int))
        times=start+np.r_[0:23,24]*h
        hours=[(d,3720,86340) for d in range(1,6)]
        self.assertTrue(session_windows(times,hours)[-1])
        self.assertFalse(session_windows(times,hours+[(2,3599,3600)])[-1])
        times[-1]+=h
        self.assertFalse(session_windows(times,hours)[-1])

    def test_weekend_and_year_boundary(self):
        from trl028 import session_windows
        hours=[(d,0,86400) for d in range(1,6)]
        def window(friday):
            return int(np.datetime64(friday,"s").astype(int))+np.r_[1:24,72]*3600
        self.assertTrue(session_windows(window("2023-01-06"),hours)[-1])
        self.assertFalse(session_windows(window("2022-12-30"),hours)[-1])
        self.assertFalse(session_windows(window("2023-01-06"),hours+[(0,1,100)])[-1])

    def test_reserved_samples(self):
        dates=np.array(["2023-12-31","2024-01-01","2025-12-31","2026-01-01",
                        "2026-09-30","2026-10-01","2027-01-01"],dtype="datetime64[s]")
        self.assertEqual(allowed(dates.astype(int)).tolist(),[True,False,False,True,True,False,False])

    def test_regime_causality_and_break(self):
        x=np.arange(2400,dtype=float)+10
        a=np.rec.fromarrays([np.arange(len(x))*3600,x,x+1,x-1,x.copy()],
                            names="time,open,high,low,close")
        before=state(a)
        self.assertTrue(learn(a,0.1,1))
        self.assertFalse(learn(a,0.1,-1))
        a.close[1000:]=20
        for first,second in zip(before,state(a)):
            np.testing.assert_array_equal(first[:1000],second[:1000])
        a.time[500:]+=3600
        self.assertFalse(state(a)[1][500:523].any())

    def test_year_gate(self):
        self.assertEqual(sign([1]*6+[0]),1/64)
        self.assertEqual(sign([0]),1)
        a=dict(n=30,net=1,dd=.01,gain=2,loss=1,gaps=0)
        b=dict(net=0,gaps=0)
        self.assertTrue(eligible([(a,b)]*3))
        self.assertFalse(eligible([(a,b)]*2))
        a["gaps"]=1
        self.assertFalse(eligible([(a,b)]*3))
