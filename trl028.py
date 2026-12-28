"""TRL-028 annual expanding-window research, nominal MT5 timestamps. No orders."""
import json, math, hashlib
from collections import defaultdict, Counter
from pathlib import Path
import numpy as np
from backtest import Bar, SignalDecision, ForexCostModel, QuantityConstraints, run_backtest
from trl027_data import ROOT, guard, connect, dump

OUT=ROOT.parent/"trl028.json"
MODES={"benchmark":1,"031":1,"032":-1}


def allowed(t):
    return (t<1704067200)|((t>=1767225600)&(t<1790812800))


def session_windows(t,schedule):
    """24 observed bars, with no missing scheduled hour. Nominal server clock."""
    hour=3600
    week=168*hour
    starts=np.arange(168)*hour
    opened=np.zeros(168,bool)
    if not schedule:
        raise ValueError("Missing session calendar")
    for day,a,b in schedule:
        if not (0<=day<7 and 0<=a<86400 and 0<=b<=86400):
            raise ValueError("Invalid session")
        start=day*86400+a
        duration=b-a if b>a else b-a+86400
        opened |= ((starts-start)%week<duration)|((start-starts)%week<hour)
    delta=np.diff(t)
    bad=(delta!=hour)
    years=t.astype("datetime64[s]").astype("datetime64[Y]")
    for i in np.flatnonzero((delta>hour)&(delta<=73*hour)&(delta%hour==0)):
        if t[i]%hour==0:
            missing=np.arange(t[i]//hour+1,t[i+1]//hour)
            bad[i]=opened[(missing+96)%168].any()
    bad |= years[1:]!=years[:-1]
    count=np.r_[0,np.cumsum(bad)]
    return np.r_[np.zeros(min(23,len(t)),bool),count[23:]==count[:-23]]


def state(r,schedule=None):
    t,c=r["time"],r["close"]
    width=np.convolve(r["high"]-r["low"],np.ones(24)/24,"valid")
    vol=np.r_[np.zeros(23),width]
    valid=(t-np.roll(t,23)==23*3600)&(vol>0)
    if schedule is not None:
        valid=session_windows(t,schedule)&(vol>0)
    valid[:23]=False
    side=np.sign(c-np.roll(c,6)).astype(int)
    key=2*(abs(c-np.roll(c,23))>3*vol)+(side>0)
    return vol,np.where(valid,side,0),np.where(valid,key,-1)


def learn(r,friction,orientation,schedule=None):
    vol,side,key=state(r,schedule)
    t=r["time"]
    i=np.flatnonzero((side!=0)&(t//3600%4==0)&(np.roll(t,-5)-t==18000)
                     &(t//86400==np.roll(t,-5)//86400))
    daily=defaultdict(list)
    for j in i:
        move=(r["open"][j+5]-r["open"][j+1])*side[j]*orientation
        daily[key[j],t[j]//86400].append((move-friction)/vol[j])
    groups=defaultdict(list)
    for (k,_),values in daily.items():
        groups[int(k)].append(float(np.mean(values)))
    return sorted(k for k,a in groups.items() if len(a)>=30 and
                  np.mean(a)>1.96*np.std(a,ddof=1)/math.sqrt(len(a)))


def replay(bars,features,v,mode,accept,spread,stress):
    p=v["trade_tick_size"]
    size=v["trade_contract_size"]
    fee=v["commission"]/size
    slip=math.ceil(spread/2)
    costs=ForexCostModel(stress*spread,stress*slip,stress*fee*100000,p)
    rules=QuantityConstraints(*(round(v[k]*size,8) for k in ("volume_min","volume_step","volume_max")))
    friction=p*(spread+2*slip)+2*fee
    counts=Counter()

    def policy(h,pos,held):
        vol,side,key,hour=features[h[-1].session]
        sign=side*MODES[mode]
        action="BUY" if sign>0 else "SELL"
        if pos:
            if not sign or action!=pos or held>=4:
                return SignalDecision("EXIT","walk_exit")
            return SignalDecision("HOLD","walk_trail",stop_distance=vol,trailing_atr_multiple=2.)
        if not sign or hour>=17:
            counts["window"]+=1
        elif key not in accept:
            counts["abstain"]+=1
        else:
            counts[action]+=1
            d=max(2*vol,v["trade_stops_level"]*p+friction)
            return SignalDecision(action,"walk_entry",stop_distance=math.ceil(d/p)*p,
                                  stop_reason="walk_stop")

    result=run_backtest(bars,initial_capital=10000.,costs=costs,constraints=rules,
        signal_policy=policy,allow_short=True,expected_interval_seconds=3600,
        liquidate_on_unobserved_gap=True,signal_history_limit=1,risk_fraction=.001,
        max_notional_fraction=1.,maximum_holding_bars=4)
    pnl=np.array([z.net_pnl for z in result.trades])
    if not math.isclose(result.final_capital-10000,pnl.sum(),abs_tol=1e-6):
        raise ArithmeticError("ledger")
    eq=np.r_[10000.,[x.equity for x in result.equity_curve]]
    peak=np.maximum.accumulate(eq)
    below=eq<peak
    duration=np.arange(len(eq))-np.maximum.accumulate(np.where(below,0,np.arange(len(eq))))
    daily={z.session[:10]:z.equity for z in result.equity_curve}
    e=np.r_[10000.,list(daily.values())]
    ret=np.diff(e)/e[:-1]
    sigma=ret.std(ddof=1)
    downside=np.sqrt(np.minimum(ret,0).dot(np.minimum(ret,0))/len(ret))
    win=pnl[pnl>0];loss=-pnl[pnl<0]
    return dict(n=len(pnl),net=float(pnl.sum()),wins=len(win),gain=float(win.sum()),
        loss=float(loss.sum()),dd=float(max(1-eq/peak)),underwater=int(duration.max()),
        worst=float(pnl.min()) if len(pnl) else None,cost=result.total_costs,
        exposed=sum(x.quantity!=0 for x in result.equity_curve)/len(bars),
        turnover=sum(f.quantity*f.reference_price for f in result.fills)/10000,
        volatility=float(sigma),sharpe=float(ret.mean()/sigma) if sigma else None,
        sortino=float(ret.mean()/downside) if downside else None,
        gaps=sum(z.exit.reason=="data_gap_liquidation" for z in result.trades),
        rejected=Counter(z.detail for z in result.rejected_orders),counts=counts)


def study(r,v,schedule=None):
    years=r["time"].astype("datetime64[s]").astype("datetime64[Y]").astype(int)+1970
    history=[]
    folds={}
    reasons={}
    p=v["trade_tick_size"]
    for year in np.unique(years):
        a=r[years==year]
        y=str(year)
        if len(a)<(2000 if year==2026 else 3000):
            reasons[y]="short"
            continue
        if not (np.all(np.diff(a["time"])>0) and np.all(a["low"]>0) and
                np.all(a["high"]>=np.maximum(a["open"],a["close"])) and
                np.all(a["low"]<=np.minimum(a["open"],a["close"])) and
                np.all(np.isfinite(a["high"]))):
            reasons[y]="invalid"
            continue
        if len(history)>=2:
            train=np.concatenate(history)
            s=train["spread"]
            if np.any(s>0):
                spread=math.ceil(np.percentile(s[s>0],90))
                friction=p*(spread+2*math.ceil(spread/2))+2*v["commission"]/v["trade_contract_size"]
                times=np.datetime_as_string(a["time"].astype("datetime64[s]"),unit="s",timezone="UTC")
                bars=[Bar(str(t),float(o),float(h),float(l),float(c))
                      for t,o,h,l,c in zip(times,a["open"],a["high"],a["low"],a["close"])]
                features=dict(zip(times,zip(*state(a,schedule),a["time"]//3600%24)))
                fold=folds[y]=dict(spread=spread,train=len(train),test=len(a),rules={})
                if schedule is not None:
                    old=state(a)[1]!=0
                    new=state(a,schedule)[1]!=0
                    fold["recovered"]=int((new&~old).sum())
                for mode,orientation in MODES.items():
                    accept=list(range(4)) if mode=="benchmark" else learn(train,friction,orientation,schedule)
                    fold["rules"][mode]=accept
                    fold[mode]=[replay(bars,features,v,mode,accept,spread,m) for m in (1,2)]
            else:
                reasons[y]="missing training spreads"
        else:
            reasons[y]="warmup"
        history.append(a)
    return dict(folds=folds,excluded=reasons)


def run(through=None, *, calendar=False):
    cat=json.loads((ROOT/"catalog.json").read_bytes())
    version=hashlib.sha256(Path(__file__).read_bytes().replace(b"\r\n",b"\n")+
                           Path("backtest.py").read_bytes().replace(b"\r\n",b"\n")).hexdigest()
    target=OUT
    if calendar:
        from trl027_audit import sessions
        hours=sessions()
        original=json.loads(OUT.read_bytes())["symbols"]
        target=OUT.with_name("trl029.json")
        version=hashlib.sha256((version+json.dumps({n:hours[n] for n in sorted(original)})).encode()).hexdigest()
    result=json.loads(target.read_bytes()) if target.exists() else dict(version=version,symbols={})
    if not calendar and result["version"].startswith("a85884d6a0c2ad1e"):
        result["version"]=version
    if result["version"]=="54a74215c55b9101609957da627c2d842154bd278ee9eef0ad798b829fbc8c62":
        # Recompute after masking unused warm-up keys. Keep the prior file until verified.
        prior=result["symbols"]
        result=dict(version=version,symbols={})
    elif result["version"]!=version:
        raise RuntimeError("Review source change before resume")
    else:
        prior={}
    m=connect()
    try:
        for n,v in cat.items():
            if through and n>through:
                continue
            if v["reason"] or v["usd_base"]:
                continue
            guard(m)
            raw=m.copy_rates_from_pos(n,m.TIMEFRAME_H1,0,99999)
            if raw is None or m.last_error()[0]!=1:
                raise RuntimeError((n,m.last_error()[0]))
            r=raw[allowed(raw["time"])]
            if calendar and original[n]["start"] is not None:
                r=r[r["time"]>=original[n]["start"]]
            digest=hashlib.sha256(b"".join(r[k].tobytes() for k in r.dtype.names)+json.dumps(v,sort_keys=True).encode()).hexdigest()
            if calendar and digest!=original[n]["sha"]:
                raise RuntimeError("Unmatched TRL-028 sample "+n)
            if n in result["symbols"]:
                if result["symbols"][n]["sha"]!=digest:
                    raise RuntimeError("history changed "+n)
                continue
            print(n,len(r),flush=True)
            result["symbols"][n]=dict(sha=digest,group=v["path"].split(chr(92))[0],
                rows=len(r),start=int(r["time"][0]) if len(r) else None,**study(r,v,hours[n] if calendar else None))
            if calendar:
                for fold in result["symbols"][n]["folds"].values():
                    for old,new in (("031","033"),("032","034")):
                        fold[new]=fold.pop(old)
                        fold["rules"][new]=fold["rules"].pop(old)
            if n in prior and prior[n]!=result["symbols"][n]:
                raise RuntimeError("Warm-up regression "+n)
            if prior.keys()<=result["symbols"].keys():
                dump(target,result)
    finally:
        m.shutdown()


if __name__=="__main__":
    import sys
    run(calendar="--trl029" in sys.argv)
