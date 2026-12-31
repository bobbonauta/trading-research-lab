import unittest
import numpy as np
from trl027_eval import simulate, MID, calibrate
from trl027_report import gate


class ResearchTests(unittest.TestCase):
    def test_candidate_calendar_scaler_and_fx(self):
        from trl027 import closed_at
        from trl041 import stats,scale,convert
        t=np.array(["2024-02-01","2026-12-01"],dtype="datetime64[s]").astype(int)
        np.testing.assert_array_equal(closed_at(t,"MN1"),
            np.array(["2024-03-01","2027-01-01"],dtype="datetime64[s]").astype(int))
        x=np.zeros((100,106),np.float32)
        x[0,98:100]=[1,10]
        x[-1,98:100]=[1,800]
        s=scale(x,*stats(x,np.arange(100)<99))
        self.assertEqual(s[0,98],1)
        self.assertEqual(s[0,99],0)
        self.assertFalse(s[1:99,98:].any())
        q={"A":(2.,3.),"B":(4.,5.)}
        legs=[("A",True),("B",False)]
        self.assertAlmostEqual(convert(1.,legs,q.get),.4)
        self.assertAlmostEqual(convert(-1.,legs,q.get),-.75)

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

    def test_session_gap_and_missing_quote(self):
        from trl034 import continuity
        t=np.arange(13)*300
        t[6:]+=300
        self.assertFalse(continuity(t,[(4,0,86400)])[-1])
        self.assertTrue(continuity(t,[(4,0,1800),(4,2100,86400)])[-1])

    def test_directional_trace_and_overlap(self):
        from trl027_eval import decisions
        r=np.rec.fromarrays([np.arange(12)*300,np.ones(12),np.ones(12),np.ones(12)],
                            names="time,open,close,spread")
        a=np.array([11])
        p=np.array([[0,0,1,-1,1,0,0]])
        data=("X",dict(trade_tick_size=.01),r,a,np.array([3600]),p,p[:,:3],
              np.array([2]),np.array([29]),p[:,:5],np.ones(1),np.ones(1))
        seen=[]
        events,_=decisions([data],{29:([.1,.8,.1],-.2,4)},3600,3900,minutes={},
                           trace=lambda *args:seen.append(args))
        self.assertEqual(events[3600]["X"][0],0)
        self.assertEqual(seen[0][3:5],(1,0))
        self.assertEqual({k for k,v in seen[0][2].items() if v},
                         {"m1_missing","disagreement","low_return","nonpositive"})

    def test_stream_maturity_is_disjoint_and_reserved(self):
        from trl035 import mature, MON, INC, DAY
        ts=np.array([MON-1,MON,MON+DAY-3600,INC-3600])
        ids=np.arange(len(ts))
        self.assertEqual(mature(ts,ids,MON,MON+DAY).tolist(),[1])
        self.assertEqual(mature(ts,ids,MON+DAY,INC).tolist(),[2])
        with self.assertRaises(ValueError):
            mature(ts,ids,MON,INC+DAY)

    def test_stream_rejects_corrupt_state(self):
        from trl035 import read
        from unittest.mock import Mock
        with self.assertRaises(ValueError):
            read(Mock(read_bytes=lambda:bytes(64)))

    def test_consumed_prefix_stable_across_repacking(self):
        from trl035 import fingerprint, verify
        def snapshot(offset=0, revision=None):
            t=np.arange(20)
            x=t.copy()
            if revision is not None:
                x[revision]+=10
            pad=lambda z:np.pad(z,(offset,0))
            return fingerprint([("X",offset,len(t))],pad(x),pad(t),pad(t)>0,
                               pad(t),np.array([11,12])+offset)
        verify(snapshot(),snapshot(5,15))
        with self.assertRaisesRegex(ValueError,"X"):
            verify(snapshot(),snapshot(5,2))
        with self.assertRaisesRegex(ValueError,"X"):
            verify(snapshot(),{})

    def test_replay_never_writes_working_state(self):
        from trl035 import advance,MON
        from unittest.mock import patch
        with patch("trl035.save") as save, patch("trl035.read") as read, patch("pathlib.Path.read_bytes",return_value=b""):
            read.return_value={"info":{"version":"e009c823632700e8","epoch":28}}
            advance(MON,reference=True)
            save.assert_not_called()

    def test_prospective_clock_and_gaps(self):
        from trl037 import FIRST, SECOND, START, END, continuous, bars
        from unittest.mock import patch
        self.assertGreater(SECOND,FIRST+3600)
        t=np.rec.fromarrays([np.arange(START,FIRST,300)],names="time")
        self.assertTrue(continuous(t,FIRST))
        t.time[5]+=60
        self.assertFalse(continuous(t,FIRST))
        with patch("trl037.now",return_value=FIRST):
            for cutoff in (START,FIRST+300,END):
                with self.assertRaises(ValueError):
                    bars(None,"X","M5",cutoff)

    def test_prospective_revision_excluded(self):
        from trl037 import FIRST, START, footprint, outcomes
        from unittest.mock import patch
        a=np.zeros(24,dtype=[("time","i8"),("close","f8")])
        a["time"]=START+np.arange(24)*300
        block=dict(decision=FIRST,names=["X","Y"],prefix={n:footprint(a[:12]) for n in "XY"})
        a["close"][1]=1.
        with patch("trl037.bars",return_value=a):
            with self.assertRaisesRegex(RuntimeError,"Insufficient mature"):
                outcomes(None,block,{})

    def test_045_same_day_outcomes_do_not_influence_selection(self):
        from trl040 import calibration, INC, CAL, DAY
        t=np.arange(INC,CAL+DAY,3600)
        n=len(t)
        zero=np.zeros(n,int)
        df=np.rec.fromarrays([t,t//DAY,zero,zero,zero,zero,zero],
                             names="t,day,s,regime,m1,thin,wide")
        z=np.tile([0.,0.,2.,1.,-1.,2.,1.],(n,1))
        y=np.tile([2.,1.,-1.,2.,1.],(n,1))
        due=t+3900
        a=calibration(df,60,z,y,due,[0])
        y[due>=CAL]=0
        b=calibration(df,60,z,y,due,[0])
        self.assertTrue(np.isfinite(a["score"]).any())
        np.testing.assert_array_equal(a["score"],b["score"])
        self.assertTrue(np.isneginf(a["score"][t<CAL]).all())

    def test_045_horizon_discontinuity(self):
        from trl040 import targets, INC, H
        t=np.arange(310)*300+INC
        t[100:]+=300
        r=np.rec.fromarrays([t,t*0+1,t*0+2,t*0+1],names="time,close,high,low")
        d=np.rec.fromarrays([[0,0],[0,101],[0.,0.],[1.,1.]],names="s,i,cost,vol")
        y,due=targets((None,{"X":r}),d)
        self.assertEqual(due[0,0],INC+1500)
        self.assertEqual(y[0,0,3],1.)
        self.assertGreater(due[0,H.index(1440)],INC+86400*2)
        self.assertEqual(due[1,H.index(60)],t[101]+4200)

    def test_044_maturity_and_purge(self):
        from trl039 import mature, CAL, DAY
        t = CAL + np.arange(-1, 300)*300
        valid = np.ones(len(t), dtype=bool)
        valid[1] = False
        ids = mature(t, valid, CAL, CAL+DAY)
        self.assertEqual(t[ids].min(), CAL+300)
        self.assertEqual(t[ids].max(), CAL+DAY-3900)
        t[10:] += 300
        self.assertFalse(mature(t, valid, CAL, CAL+DAY)[2:10].any())

    def test_044_cost_gate(self):
        from trl027_report import gate
        day = dict(stats=dict(active_days=31, net=1., pf=1.1, dd=.01,
                              uncertain=0, concentration=.5),
                   counters={n: dict(entries=30) for n in "AB"},
                   daily={i: 1. for i in range(31)})
        ref = dict(stats=dict(net=0., uncertain=0))
        self.assertTrue(gate(day, day, ref, ref))
        self.assertFalse(gate(day, dict(day, stats=dict(day["stats"], net=-1.)), ref, ref))
        self.assertFalse(gate(day, day, ref, dict(stats=dict(net=0., uncertain=1))))

    def test_stream_2027_window(self):
        from unittest.mock import patch, Mock
        from types import SimpleNamespace
        import trl037, trl038 as stream
        from calendar import timegm
        jan=timegm((2027,1,1,0,0,0))
        self.assertEqual(trl037.END,jan)
        self.assertEqual(stream.END,jan+365*86400)
        obj=object.__new__(stream.Stream)
        obj.s=dict(files={},ledger={},cursors={})
        obj.blocks={}
        for t in (jan-900,jan,stream.END-900):
            obj.attach(dict(t=t,items=[dict(n="X")]),"hash")
        self.assertEqual([o["status"] for o in obj.s["ledger"].values()],
                         ["waiting"]*4+["invalid"]*2)
        m=Mock()
        with patch("trl038.guard"), patch("trl038.time.time",return_value=jan), patch("trl038.SERVER_OFFSET",7200):
            for delta in (10800,7200):
                m.symbol_info_tick.return_value=SimpleNamespace(time=jan+delta)
                stream.synchronized(m)
                self.assertEqual(stream.now(),jan+delta)
            m.symbol_info_tick.return_value=None
            with self.assertRaises(ConnectionError):
                stream.synchronized(m)
            with self.assertRaises(ValueError):
                stream.recent(m,"X","M5",stream.END-300,stream.END+300)

    def test_stream_consolidates_then_revokes(self):
        from trl038 import transition
        o=dict(status="waiting")
        transition(o,100,"a")
        transition(o,159,"a")
        self.assertEqual(o["status"],"provisional")
        transition(o,160,"b")
        self.assertEqual(o["status"],"revised")
        transition(o,220,"b")
        self.assertEqual(o["status"],"stable")
        transition(o,550,None)
        self.assertEqual(o["status"],"stable")
        transition(o,620,"c")
        self.assertEqual(o["status"],"revoked")
        transition(o,900,"c")
        self.assertEqual(o["status"],"revoked")

    def test_missing_breaks_consensus(self):
        from trl038 import transition
        o=dict(status="waiting")
        for t,fp in [(10,"a"),(80,None),(150,"a")]:
            transition(o,t,fp)
        self.assertEqual(o["status"],"provisional")
        transition(o,210,"a")
        self.assertEqual(o["status"],"stable")
