"""Preserve the frozen experiment. Collect closed bars in disjoint daily increments."""
from collections import defaultdict, Counter
from datetime import datetime, timezone
import csv, json, hashlib, shutil
import numpy as np
from trl027_data import ROOT, TERMINAL, connect, guard, save, dump, END
import io

DAY=86400
CONTROL=int(datetime(2027,1,1,tzinfo=timezone.utc).timestamp())
VALIDATION=CONTROL+90*DAY
RESERVED=VALIDATION+91*DAY


def preflight(start, stop, times):
    days=np.unique(np.asarray(times,dtype=np.int64)//DAY)
    count=int(((days*DAY>=start)&(days*DAY<stop)).sum())
    if stop-start<30*DAY or count<30:
        raise ValueError("Insufficient distinct days for 30 active days")
    return count


def sessions():
    out=defaultdict(list)
    file=TERMINAL/"MQL5/Files/TRL027_sessions.csv"
    if file.exists():
        with file.open(encoding="cp1252") as stream:
            for n,d,_,a,b in list(csv.reader(stream))[1:]:
                out[n].append((int(d),int(a),int(b)))
    return out


def gaps(times, schedule):
    missing=np.setdiff1d(np.arange(times[0],times[-1],300),times,assume_unique=True)
    if not schedule:
        return {"unknown":len(missing)}
    week=7*DAY
    x=(missing+4*DAY)%week
    inside=np.zeros(len(x),bool)
    for d,a,b in schedule:
        duration=b-a if b>a else b-a+DAY
        inside |= ((x-d*DAY-a)%week<duration)|((d*DAY+a-x)%week<300)
    return {"outside_current_hours":int((~inside).sum()),"unresolved_inside":int(inside.sum())}


def audit(cat):
    hours=sessions()
    days=set()
    out={}
    for n,v in cat.items():
        if v["reason"]:
            continue
        t=np.load(ROOT/(n+"-M5.npy"),mmap_mode="r")["time"]
        days.update((t//DAY).tolist())
        out[n]=dict(sessions=hours.get(n,[]),gaps=gaps(t,hours.get(n)))
    dump(ROOT/"coverage.json",out)
    totals=Counter()
    for v in out.values():
        totals.update(v["gaps"])
    print("sessions",len(hours),"coverage",len(out),totals)
    return days


def update(cat):
    m=connect()
    try:
        # Last fully elapsed nominal day with a safety day for broker offset.
        stop=min(int(datetime.now(timezone.utc).timestamp())//DAY*DAY-DAY,VALIDATION)
        for n,v in cat.items():
            if v["reason"]:
                continue
            for day in range(END,stop,DAY):
                for tf in v["bars"]:
                    p=ROOT/f"{n}-{tf}-{day}.npy"
                    check=p.with_suffix(".sha256")
                    if p.exists() and check.exists() and hashlib.sha256(p.read_bytes()).hexdigest()==check.read_text():
                        continue
                    guard(m)
                    if shutil.disk_usage(ROOT).free<15*2**30:
                        raise RuntimeError("Low space")
                    r=m.copy_rates_range(n,getattr(m,"TIMEFRAME_"+tf),
                        datetime.fromtimestamp(day,timezone.utc),datetime.fromtimestamp(day+DAY-1,timezone.utc))
                    if r is None or not len(r) or m.last_error()[0]!=1:
                        continue
                    seconds={"M1":60,"M5":300,"M15":900,"M30":1800,"H1":3600,"H4":14400,
                             "H8":28800,"D1":DAY,"W1":7*DAY,"MN1":31*DAY}[tf]
                    if (r["time"][0]<day or r["time"][-1]>=day+DAY or r["time"][-1]+seconds>stop
                        or np.any(np.diff(r["time"])<=0) or not np.all((r["low"]>0)&
                        (r["low"]<=np.minimum(r["open"],r["close"]))&
                        (r["high"]>=np.maximum(r["open"],r["close"])))):
                        continue
                    buf=io.BytesIO()
                    np.save(buf,r,allow_pickle=False)
                    save(p,buf.getvalue())
                    save(check,hashlib.sha256(buf.getvalue()).hexdigest().encode())
    finally:
        m.shutdown()


if __name__=="__main__":
    import sys
    cat=json.loads((ROOT/"catalog.json").read_bytes())
    if "--update" in sys.argv:
        update(cat)
    audit(cat)
    if "--preflight" in sys.argv:
        days=set()
        for n,v in cat.items():
            if v["reason"]:
                continue
            for p in ROOT.glob(n+"-M5-*.npy"):
                if hashlib.sha256(p.read_bytes()).hexdigest()!=p.with_suffix(".sha256").read_text():
                    raise ValueError("Invalid increment")
                times=np.load(p,allow_pickle=False)["time"]
                days.update((times//DAY*DAY).tolist())
        print("Control days",preflight(CONTROL,VALIDATION,list(days)))
