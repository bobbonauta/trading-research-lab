"""Paired energy studies, no broker orders. Run one frozen hypothesis at a time."""
from collections import Counter, defaultdict
from datetime import datetime, timezone, timedelta
from pathlib import Path
import math, json, hashlib, sys, shutil
import numpy as np
from backtest import ForexTick, ForexCostModel, QuantityConstraints, execute_eurusd_ticks
from trl027_data import ROOT, dump, connect, guard
from trl027_audit import sessions, checked
from trl027_eval import Quotes
from trl028 import state
from trl028_report import sign

OUT=ROOT.parent/"trl030.json"
NAMES=("XBRUSD","XNGUSD","XTIUSD")
UTC=timezone.utc
START,MID,END=[int(datetime(2026,m,1,tzinfo=UTC).timestamp()) for m in (4,7,10)]


def signals(n,r,hours,groups,mode):
    t=r["time"]
    if mode==38:
        for i in np.flatnonzero((t+300>=START)&(t+600<END)&(t-np.roll(t,23)==6900)
                                &(np.roll(t,23)//86400==(t+600)//86400)):
            prev=r[i-23:i]
            avg=float(np.mean(prev["high"]-prev["low"]))
            body=r["close"][i]-r["open"][i]
            if avg>0 and abs(body)>=2*avg and r["tick_volume"][i]>=2*np.median(prev["tick_volume"]):
                yield int(t[i])+300,n,int(t[i])+600,-int(np.sign(body)),avg
        return
    vol,side,key=state(r,hours)
    for i in np.flatnonzero((t+3600>=START)&(t+3600<END)&(t//3600%24<17)&(side!=0)):
        s=int(side[i])
        if mode==35:
            if key[i] not in groups:
                continue
        elif mode==36:
            if key[i]>=2 or abs(r["close"][i]-r["close"][i-6])<2*vol[i]:
                continue
        elif mode==37:
            if key[i]<2:
                continue
            prior=r[i-23:i]
            if not (r["close"][i]>max(prior["high"]) if s>0 else r["close"][i]<min(prior["low"])):
                continue
        else:
            raise ValueError(mode)
        start=int(t[i])+3600
        end=start+4*3600
        for k in range(1,5):
            if i+k>=len(t) or t[i+k]!=t[i]+3600*k or side[i+k]!=s:
                end=start+k*3600
                break
        yield start,n,end,s if mode==37 else -s,float(vol[i])


def dt(t):
    return datetime.fromtimestamp(t,UTC)


def play(raw,t,end,s,vol,v,equity,mult):
    ms,b,a=raw
    p=v["trade_tick_size"]
    digits=v["digits"]
    if not 0<b[0]<a[0]:
        return "invalid"
    slip=max(1,math.ceil(round((a[0]-b[0])/p)/2))*mult
    ask=np.round(b+mult*(a-b),digits)
    entry=float(ask[0] if s>0 else b[0])+s*slip*p
    stop=round(entry-s*math.ceil(2*vol/p)*p,digits)
    if stop<=0 or s*((b[0] if s>0 else ask[0])-stop)<=v["trade_stops_level"]*p:
        return "spread"
    unit=abs(entry-stop)+slip*p
    risk=min(10000,equity)*.001
    size=v["trade_contract_size"]
    step=round(size*v["volume_step"],8)
    q=round(math.floor(min(risk/unit,equity/entry,size*v["volume_max"])/step)*step,8)
    rules=QuantityConstraints(round(size*v["volume_min"],8),step,size*v["volume_max"])
    if q<rules.min_quantity:
        return "minimum"
    def ticks():
        for i,stamp in enumerate(ms):
            if not 0<b[i]<a[i] or (i and stamp-ms[i-1]>60000):
                return
            yield ForexTick.from_mt5(dt(int(stamp)/1000),b[i],ask[i],digits=digits,continuous=True)
    try:
        z=execute_eurusd_ticks(ticks(),signal_close=dt(t),exit_close=dt(end),
            side="BUY" if s>0 else "SELL",quantity=q,stop=stop,
            costs=ForexCostModel(0,slip,0,p),rules=rules,tick_size=p,
            min_stop_ticks=v["trade_stops_level"],max_gap=timedelta(seconds=60),
            equity_usd=equity,leverage=1/v["margin_ratio"],rollovers=(),decision_minutes=5)
    except ValueError as exc:
        if str(exc)!="incomplete tick path":
            raise
        marks=b if s>0 else ask
        valid=(b>0)&(a>b)
        worst=float(np.min(s*(marks[valid]-entry)-slip*p))*q
        return end,min(-risk,worst),None,q*unit
    if abs(z.gross_pnl-z.total_costs-z.net_pnl)>1e-7:
        raise ArithmeticError("ledger")
    return datetime.fromisoformat(z.exit.fill_session).timestamp(),z.net_pnl,z.total_costs,q*unit


def summary(book,counters):
    pnl=np.array([row[2] for row in book],float)
    eq=np.r_[10000.,10000+np.cumsum(pnl)]
    dd=float(max(1-eq/np.maximum.accumulate(eq)))
    daily=Counter()
    by=Counter()
    trades=Counter()
    for t,n,x,c,r in book:
        daily[t//86400]+=x
        by[n]+=x
        trades[n]+=1
    wins=sum(x for x in pnl if x>0)
    losses=-sum(x for x in pnl if x<0)
    positive=[x for x in by.values() if x>0]
    return dict(n=len(book),wins=int((pnl>0).sum()),net=float(pnl.sum()),
        pf=float(wins/losses) if losses else None,dd=dd,days=len(daily),
        p=sign(daily.values()),symbol_net=by,trades=trades,reasons=counters,
        known_costs=sum(c for _,_,_,c,_ in book if c is not None),
        uncertain=sum(c is None for _,_,_,c,_ in book),
        breaches=sum(bool(x< -r-1e-7) for _,_,x,_,r in book),
        concentration=max(positive)/sum(positive) if positive else None)


def qualifies(row,stress,ref=None,attempts=3):
    return (row["days"]>=30 and sum(x>=30 for x in row["trades"].values())>=2
        and row["net"]>max(0,ref["net"] if ref else 0)
        and (row["pf"] is None or row["pf"]>1) and row["dd"]<.02
        and not row["uncertain"] and not any(row["reasons"].get(k) for k in ("invalid","missing"))
        and (row["concentration"] or 1)<=.7 and (not stress or row["p"]<=.05/attempts))


def run(mode):
    if mode not in (35,36,37,38):
        raise ValueError(mode)
    cat=json.loads((ROOT/"catalog.json").read_bytes())
    prior=json.loads((ROOT.parent/"trl029.json").read_bytes())["symbols"]
    hours=sessions()
    events=[]
    digest=hashlib.sha256()
    for file in (__file__,"trl028.py","trl027_eval.py","backtest.py","trl028_report.py"):
        digest.update(Path(file).read_bytes().replace(b"\r\n",b"\n"))
    for n in NAMES:
        v=cat[n]
        tf="M5" if mode==38 else "H1"
        r=checked(ROOT/(n+"-"+tf+".npy"),v["bars"][tf][3])
        r=r[r["time"]<END]
        groups=prior[n]["folds"]["2026"]["rules"]["034"]
        digest.update(json.dumps([v,groups,hours[n]],sort_keys=True).encode())
        events.extend(signals(n,r,hours[n],groups,mode))
    ident=digest.hexdigest()
    data=json.loads(OUT.read_bytes()) if OUT.exists() else dict(version=ident,tests={})
    if data["version"]!=ident and not (mode==38 and
            data["version"]=="af2c4fa907a72b0063f8a814e55aab9e242b01b5a347536f343ded44b1b700ba"
            and data.setdefault("short_version",ident)==ident):
        raise RuntimeError("Inputs changed")
    tests=data["tests"]
    if str(mode) in tests:
        print(tests[str(mode)])
        return
    if mode>35 and (str(mode-1) not in tests or tests[str(mode-1)]["passed"]):
        raise RuntimeError("Sequence gate")
    m=connect()
    quotes=Quotes(m)
    books=defaultdict(list)
    counters=defaultdict(Counter)
    balance=defaultdict(lambda:10000.)
    busy=defaultdict(float)
    checkpoint=data.get("resume",{})
    if checkpoint:
        if checkpoint["mode"]!=mode:
            raise RuntimeError("Resume pending")
        books.update(checkpoint["books"])
        counters.update({k:Counter(v) for k,v in checkpoint["counters"].items()})
        balance.update(checkpoint["balance"])
        busy.update(checkpoint["busy"])
        quotes.hashes.update(checkpoint["hashes"])
    try:
        for n in NAMES:
            info=m.symbol_info(n)
            if any(getattr(info,k)!=cat[n][k] for k in ("trade_contract_size","volume_step",
                    "volume_min","volume_max","trade_tick_size","trade_stops_level","currency_profit")):
                raise RuntimeError("Contract changed "+n)
        start=checkpoint.get("next",START)
        ordered=sorted(events)
        for day in range(start,END,86400):
            if shutil.disk_usage(ROOT).free<100*2**30:
                raise RuntimeError("disk reserve")
            for n in NAMES:
                if dt(day).weekday()<5:
                    quotes.get(n,day+43200,day+43200+60)
            for t,n,end,s,vol in ordered:
                if not day<=t<day+86400:
                    continue
                raw=None
                for mult in (1,2):
                    key=("dev" if t<MID else "control")+str(mult)
                    c=counters[key]
                    c["signals"]+=1
                    if t<busy[key]:
                        c["busy"]+=1
                        continue
                    if raw is None:
                        raw=quotes.get(n,t,end)
                    if raw is None:
                        c["missing"]+=1
                        continue
                    z=play(raw,t,end,s,vol,cat[n],balance[key],mult)
                    if isinstance(z,str):
                        c[z]+=1
                        continue
                    busy[key],net,cost,risk=z
                    balance[key]+=net
                    books[key].append((t,n,net,cost,risk))
            if dt(day).day==1 or (day-start)//86400%14==13:
                print(dt(day).date(),flush=True)
                data["resume"]=dict(mode=mode,next=day+86400,books=books,counters=counters,
                                    balance=balance,busy=busy,hashes=quotes.hashes)
                dump(OUT,data)
    finally:
        quotes.close()
        m.shutdown()
    data.pop("resume",None)
    fingerprint=hashlib.sha256(json.dumps(quotes.hashes,sort_keys=True).encode()).hexdigest()
    if data.setdefault("ticks",fingerprint)!=fingerprint:
        raise RuntimeError("Tick sample changed")
    data["days"]={n:sum(k.startswith(n) for k in quotes.hashes) for n in NAMES}
    rows={k:summary(books[k],counters[k]) for k in ("dev1","dev2","control1","control2")}
    passed=all(qualifies(v,k.endswith("2"),tests["35"][k] if mode!=35 else None,4 if mode==38 else 3)
               for k,v in rows.items())
    tests[str(mode)]=dict(rows,passed=passed)
    dump(OUT,data)
    print(rows,passed)


if __name__=="__main__":
    run(int(sys.argv[1]))
