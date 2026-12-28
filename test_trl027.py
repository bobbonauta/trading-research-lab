import unittest
import numpy as np
from trl027_eval import simulate, MID, calibrate
from trl027_report import gate


class ResearchTests(unittest.TestCase):
    def test_calendar_preflight(self):
        from trl027_audit import preflight, DAY, CONTROL, VALIDATION, RESERVED
        days=CONTROL+np.arange(90)*DAY
        with self.assertRaisesRegex(ValueError,"still open"):
            preflight(CONTROL,VALIDATION,days,asof=VALIDATION-1)
        with self.assertRaises(ValueError):
            preflight(CONTROL,CONTROL+15*DAY,days)
        with self.assertRaises(ValueError):
            preflight(CONTROL,VALIDATION,np.repeat(days[:29],100))
        self.assertEqual(preflight(CONTROL,VALIDATION,days),90)
        self.assertGreater(RESERVED,VALIDATION)

    def test_schedule_is_not_historical_proof(self):
        from trl027_audit import gaps
        self.assertEqual(gaps(np.array([0,900]),[]),{"unknown":2})
        self.assertEqual(gaps(np.array([0,900]),[(4,300,600)]),
                         {"outside_current_hours":1,"unresolved_inside":1})

    def test_flat_and_insufficient_never_call_broker(self):
        e = (0, 1, .01, 1., True, .001, None, .001, 12)
        events = {MID: {"A": e}, MID+300: {"A": (*e[:4], False, *e[5:])}}
        r = simulate(events, {}, {"A": None}, None, False, False, False)
        c = r["counters"]["A"]
        self.assertEqual((c["available"], c["analyzed"], c["FLAT"], c["insufficient"]), (2,1,1,1))
        self.assertFalse(gate(r,r,r,r))
        self.assertEqual(r["book"], [])

    def test_calibration_purges_boundary(self):
        r = np.rec.fromarrays([MID - 7500 + np.arange(30)*300], names="time")
        ii = np.array([11,12])
        t = r["time"][ii]+300
        y = np.array([[2,1,-1],[0,-9,9]])
        a = ("A",{},r,ii,t,None,None,None,np.array([25,25]),y,None,None)
        self.assertEqual(calibrate([a])[25], [[0.,0.,1.],None,1])

    def test_shared_uncertainty_veto(self):
        case = dict(stats=dict(active_days=31, net=1, pf=2, dd=.01, uncertain=0, concentration=.5),
                    counters={x:dict(entries=31) for x in "AB"}, daily={i:1 for i in range(31)})
        ref = dict(stats=dict(net=0, uncertain=0))
        self.assertTrue(gate(case,case,ref,ref))
        ref["stats"]["uncertain"] = 1
        self.assertFalse(gate(case,case,ref,ref))
