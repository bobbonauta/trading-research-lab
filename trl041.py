"""EXP-046. Observational data repair and one paired replay of EXP-045."""
import math
import io
import json
import time
from collections import Counter
import numpy as np
from trl027_data import ROOT, connect, guard, save, dump, bid_minutes, START
from trl027_audit import checked, DAY

OUT=ROOT/"046"
LIMIT=1789516800
CAL=1785542400
INC=1782864000
FIT=1777593600
MON=1780272000
CAT=json.loads((ROOT/"catalog.json").read_bytes())
INV=json.loads((ROOT/"045/inventory.json").read_bytes())
NAMES=sorted(r["symbol"] for r in INV if not r["excluded"])
CROSS=[r["symbol"] for r in INV if r["excluded"].startswith("historical cross")]
FIELDS=("open","high","low","close")


def archive(n,tf):
    spec=CAT[n]["bars"].get(tf)
    return checked(ROOT/f"{n}-{tf}.npy",spec[3]) if spec else None


def matched(a,b,p):
    _,i,j=np.intersect1d(a["time"],b["time"],return_indices=True)
    return [len(i),int(sum(np.logical_and.reduce([abs(a[k][i]-b[k][j])<p*.5 for k in FIELDS]))),
            int(sum(a["tick_volume"][i]==b["tick_volume"][j])),int(sum(a["spread"][i]==b["spread"][j]))]


def recover(extra=False):
    OUT.mkdir(exist_ok=True)
    m=connect()
    try:
        for n in (additional() if extra else NAMES):
            path=OUT/f"{n}-minutes.json"
            if path.exists():
                continue
            guard(m)
            p=CAT[n]["trade_tick_size"]
            if extra:
                native=m.copy_rates_from_pos(n,m.TIMEFRAME_M1,1,m.terminal_info().maxbars-2)
                with np.load(OUT/f"{n}-fx.npz") as f: bars=f["M5"]
                if native is None or len(native)<10:
                    raise ValueError("No native overlap "+n)
            else:
                native=archive(n,"M1")
                bars=archive(n,"M5")
            first=max(START,int(bars["time"][0]))
            stop=LIMIT if extra else min(int(native["time"][0]),LIMIT)
            # Pull bounded intervals even when MT5 reports success outside the request.
            earliest=m.copy_rates_from_pos(n,m.TIMEFRAME_M1,0,m.terminal_info().maxbars-1)
            info=dict(maxbars=m.terminal_info().maxbars,oldest=int(earliest["time"][0]) if earliest is not None and len(earliest) else None)
            overlap=max(first,int(native["time"][0]))
            sample=m.copy_ticks_range(n,overlap,overlap+2*DAY-1,m.COPY_TICKS_ALL)
            rebuilt=bid_minutes(sample,p,native.dtype)
            info["overlap"]=matched(native[native["time"]>=overlap][:2880],rebuilt,p)
            if info["overlap"][0]<10 or info["overlap"][1]<.95*info["overlap"][0]:
                print("weak overlap",n,info,flush=True)
            excluded=[] if extra else [native["time"]]
            for f in ROOT.glob(n+"-M1-*.npy"):
                excluded.append(checked(f)["time"])
            existing=np.concatenate(excluded) if excluded else np.empty(0,np.int64)
            report=[]
            for t in range(first//DAY*DAY,stop,DAY*3):
                end=min(t+3*DAY,stop)
                dest=OUT/f"{n}-{t}.npz"
                if dest.exists():
                    with np.load(dest) as f:
                        report.append(f["counts"].tolist())
                    continue
                guard(m)
                r=m.copy_rates_range(n,m.TIMEFRAME_M1,t,end-1)
                if r is None:
                    r=np.empty(0,native.dtype)
                count=len(r)
                r=r[(r["time"]>=t)&(r["time"]<end)]
                tick=m.copy_ticks_range(n,t,end-1,m.COPY_TICKS_ALL)
                if tick is None or m.last_error()[0]!=1:
                    tick=m.copy_ticks_range(n,t,end-1,m.COPY_TICKS_ALL)
                a=bid_minutes(tick,p,native.dtype)
                a=a[(a["time"]>=t)&(a["time"]<end)]
                tick_count=0 if tick is None else len(tick)
                del tick
                # Check every reconstructed five-minute group against the archived feed.
                if len(a):
                    k=a["time"]//300*300
                    i=np.r_[0,np.flatnonzero(np.diff(k))+1]
                    b=a[i].copy()
                    b["time"]=k[i]
                    b["close"]=a["close"][np.r_[i[1:],len(a)]-1]
                    b["high"]=np.maximum.reduceat(a["high"],i)
                    b["low"]=np.minimum.reduceat(a["low"],i)
                    b["tick_volume"]=np.add.reduceat(a["tick_volume"],i)
                    idx=np.searchsorted(bars["time"],b["time"]).clip(max=len(bars)-1)
                    good=(bars["time"][idx]==b["time"]) & np.logical_and.reduce(
                        [abs(bars[f][idx]-b[f])<p*.5 for f in FIELDS])
                    a=a[np.repeat(good,np.diff(np.r_[i,len(a)]))]
                fresh=a[~np.isin(a["time"],r["time"])]
                combined=np.sort(np.concatenate((r,fresh)),order="time")
                combined=combined[~np.isin(combined["time"],existing)]
                counts=[t,end,count,len(r),tick_count,len(a),len(combined)]
                buf=io.BytesIO()
                np.savez_compressed(buf,bars=combined,counts=counts)
                save(dest,buf.getvalue())
                report.append(counts)
            info.update(windows=report,added=sum(v[-1] for v in report))
            dump(path,info)
            print(n,info["overlap"],info["added"],flush=True)
    finally:
        m.shutdown()


def uncertain():
    import trl027_eval as ev
    m=connect()
    q=ev.Quotes(m)
    result=[]
    try:
        for z in json.loads((ROOT/"045/D0.json").read_bytes())["book"]:
            if not z["uncertain"]:
                continue
            n,t=z["symbol"],z["entry"]
            r=archive(n,"M5")
            j=np.searchsorted(r["time"],t)-1
            v=CAT[n]
            p=v["trade_tick_size"]
            w=r[j-12:j+1]
            vol=max(p,float(np.maximum(w["high"][1:]-w["low"][1:],abs(np.diff(w["close"]))).mean()))
            d=max(v["trade_stops_level"],math.ceil(2*vol/p))
            ms,bid,ask=q.get(n,t,t+3600)
            k=np.flatnonzero(np.diff(ms)>60000)
            qty=z["margin"]/v["margin_ratio"]/(ask[0]+2*p*max(1,math.ceil(round((ask[0]-bid[0])/p)/2)))
            qty=round(qty,8)
            gap=None
            if len(k):
                i=k[0]
                a,b=int(ms[i]),int(ms[i+1])
                again=m.copy_ticks_range(n,a//1000,b//1000+1,m.COPY_TICKS_ALL)
                inside=None if again is None else int(sum((again["time_msc"]>a)&(again["time_msc"]<b)))
                gap=[a,b,inside]
            result.append(dict(symbol=n,time=t,side=z["side"],quantity=qty,
                entry=float(ask[0]+p*max(1,math.ceil(round((ask[0]-bid[0])/p)/2))),
                stop=round(float(r["close"][j]-z["side"]*d*p),v["digits"]),gap=gap,
                ticks=len(ms),net=z["net"],cost=z["costs"],same_day_hash=q.hashes[n+str(t//DAY)]==
                json.loads((ROOT/"045/D-ticks.json").read_bytes())[n+str(t//DAY)]))
        dump(OUT/"uncertain.json",result)
        print(result)
    finally:
        m.shutdown()


def revisions():
    from trl038 import DIR,read,footprint
    m=connect()
    try:
        state=max([read(p) for p in DIR.glob("current*.pt")],key=lambda s:s["serial"])
        blocks={t:read(DIR/f"forecast-{t}.pt") for t in state["files"]}
        cache={}
        stats=Counter()
        historical=state["anomalies"][:399]
        if len({a["id"] for a in historical})!=399: raise ValueError("Anomaly lineage")
        for a in historical:
            t,i,k=a["id"]
            o=state["ledger"][t,i,k]
            if o["status"]!="revoked": raise ValueError("Revision state")
            b=blocks[t]
            item=b["items"][i]
            n=item["n"]
            if n not in cache:
                cache[n]=m.copy_rates_from_pos(n,m.TIMEFRAME_M5,0,1800)
            r=cache[n]
            if r is None:
                stats["missing"]+=1
                continue
            j=np.searchsorted(r["time"],t)
            a=r[j-12:j]
            y=r[j:j+(3,12)[k]]
            if not np.array_equal(a["time"],np.arange(t-3600,t,300)) or len(y)!=(3,12)[k]:
                stats["timestamp_or_gap"]+=1
                continue
            inp=footprint(a)!=item["prefix"]
            out=footprint(y)!=o["fp"]
            stats[f"input{int(inp)}_target{int(out)}"]+=1
            if inp:
                x=b["x"][i]
                stats["volume_change"]+=int(not np.allclose(x[:,12],np.log1p(a["tick_volume"]),atol=1e-5))
                p=state["catalog"][n]["trade_tick_size"]
                stats["spread_change"]+=int(not np.allclose(x[:,8],a["spread"]*p,atol=p/2))
                stats["price_change"]+=int(abs(a["close"][-1]-item["close"])>p/2 or
                    not np.allclose(x[1:,0],np.diff(np.log(a["close"])),atol=1e-8))
            stats["label_mismatch"]+=int(item["a"] and int(o["y"][0])!=1+int(o["delta"]>item["cost"])-int(o["delta"]<-item["cost"]))
            stats["changed_target_close"]+=int(abs(y["close"][-1]-item["close"]-o["delta"])>1e-8)
            stats["after_restart"]+=int(o["changed"]>=1798713555)
        stats["revisions_before_stable"]=sum(o.get("revisions",0) for o in state["ledger"].values())
        print(state["serial"],stats)
        dump(OUT/"first399.json",dict(serial=state["serial"],stats=stats))
    finally:
        m.shutdown()


def route(currency,available):
    if currency=="USD":
        return []
    paths=[(currency,[])]
    for _ in range(2):
        nxt=[]
        for cur,legs in paths:
            for n in sorted(available):
                v=CAT[n]
                a,b=v["currency_base"],v["currency_profit"]
                if n!=a+b or cur not in (a,b):
                    continue
                new=b if cur==a else a
                path=legs+[(n,cur==a)]
                if new=="USD":
                    return path
                nxt.append((new,path))
        paths=nxt
    return None


def convert(value,legs,quotes):
    for name,direct in legs:
        bid,ask=quotes(name)
        if direct:
            value=value*np.where(value>0,bid,ask)
        else:
            value=value/np.where(value>0,ask,bid)
    return value


def cross_history():
    from trl027 import TF,closed_at
    from trl034 import clean
    m=connect()
    try:
        for n in CROSS:
            path=OUT/f"{n}-fx.json"
            if path.exists(): continue
            guard(m)
            v=m.symbol_info(n)
            legs=route(v.currency_profit,NAMES)
            margin=route(v.currency_margin,NAMES)
            row=dict(profit=v.currency_profit,margin=v.currency_margin,profit_route=legs,
                     margin_route=margin,reason="",size=v.trade_contract_size,tick=v.trade_tick_size)
            if not legs or margin is None or v.expiration_time or v.start_time or v.trade_calc_mode not in (0,2,5):
                row["reason"]="route or expiry"
            elif v.point!=v.trade_tick_size or min(v.bid,v.trade_tick_value,v.volume_min)<=0:
                row["reason"]="grid or tick"
            else:
                def current(name):
                    h=m.symbol_info(name)
                    return h.bid,h.ask
                tv=float(convert(v.trade_contract_size*v.trade_tick_size,legs,current))
                row.update(estimated_tick=tv,broker_tick=v.trade_tick_value)
                unit=v.volume_min*v.trade_contract_size
                native=unit*(v.ask if v.trade_calc_mode==2 else 1)
                denom=-float(convert(-native,margin,current))
                calc=[m.order_calc_margin(k,n,v.volume_min,price) for k,price in ((0,v.ask),(1,v.bid))]
                if not all(calc) or denom<=0 or abs(tv/v.trade_tick_value-1)>.02:
                    row["reason"]="tick or margin discrepancy"
                else:
                    row.update(ratio=max(calc)/denom,mode=v.trade_calc_mode)
                    out={}
                    for tf in ["M5"]+[f for f in TF if f!="M5"]:
                        r=m.copy_rates_range(n,getattr(m,"TIMEFRAME_"+tf),START,LIMIT-1)
                        if r is None: continue
                        r=clean(r[(r["time"]>=START)&(closed_at(r["time"],tf)<=LIMIT)])
                        if r is not None: out[tf]=r
                        if tf=="M5" and (r is None or r["time"][0]>=CAL):
                            break
                    if "M5" not in out or out["M5"]["time"][0]>=CAL:
                        row["reason"]="M5 unavailable"
                    else:
                        row["rows"]={k:len(v) for k,v in out.items()}
                        buf=io.BytesIO()
                        np.savez_compressed(buf,**out)
                        save(OUT/f"{n}-fx.npz",buf.getvalue())
            dump(path,row)
            print(n,row["reason"],row.get("rows",{}).get("M5"),flush=True)
    finally:
        m.shutdown()


def warmup():
    from trl027 import TF,closed_at
    m=connect()
    try:
        for n in NAMES+CROSS:
            path=OUT/f"{n}-context.npz"
            if path.exists(): continue
            guard(m)
            items={}
            for tf in ("MN1","W1","D1","H8","H4","H1","M30","M15"):
                a=m.copy_rates_from(n,getattr(m,"TIMEFRAME_"+tf),START-1,15)
                if a is not None:
                    a=a[closed_at(a["time"],tf)<=START]
                    if len(a):
                        items[tf]=a[-13:]
            if items:
                b=io.BytesIO()
                np.savez_compressed(b,**items)
                save(path,b.getvalue())
        print("warmup",len(list(OUT.glob("*-context.npz"))))
    finally:
        m.shutdown()


def scale(x,mu,std):
    normalized=np.clip((x-mu)/std,-8,8).astype(np.float32)
    for j in range(26,106,8):
        normalized[:,j+1:j+8]*=x[:,j,None]
    return normalized


def stats(x,valid):
    mu=np.zeros(106)
    sd=np.ones(106)
    for j in range(106):
        if j in (5,6,25) or (j>=26 and (j-26)%8==0):
            continue
        take=valid if j<26 else valid & (x[:,26+8*((j-26)//8)]>0)
        if take.any():
            a=x[take,j].astype(float)
            mu[j]=a.mean()
            sd[j]=a.std() if a.std()>1e-8 else 1.
    return mu,sd


def basket(bars,origin,stop):
    total=np.zeros((stop-origin)//300+2)
    for n in NAMES:
        if n not in bars:continue
        r=bars[n]
        t=r["time"]
        ix=(t[1:]+300-origin)//300
        ok=np.diff(t)==300
        np.add.at(total,ix[ok],np.diff(np.log(r["close"]))[ok])
    return total/len(NAMES)


def minutes(n):
    from trl034 import clean
    native=archive(n,"M1") if n in NAMES else None
    rows=[native[native["time"]<LIMIT]] if native is not None else []
    rows.extend(checked(p) for p in ROOT.glob(n+"-M1-*.npy") if int(p.stem.split("-")[-1])<LIMIT)
    info=json.loads((OUT/f"{n}-minutes.json").read_bytes())
    if info["overlap"][1]>=.95*info["overlap"][0] and info["overlap"][0]>=10:
        for t,*_ in info["windows"]:
            with np.load(OUT/f"{n}-{t}.npz") as src:
                rows.append(src["bars"])
    if not rows:return None
    a=np.sort(np.concatenate(rows),order="time")
    return clean(a[a["time"]<LIMIT])


def schema():
    from trl027 import TF
    return ["ret","accel","vol_price","high_gap","low_gap","up_fail","down_fail",
            "location","spread","spread_vol","slip_vol","cost_vol","ticks","volume",
            "liquidity","sin_time","cos_time","sin_day","cos_day","basket","relative",
            "corr","logprice","risk","margin","continuous"]+[
                f"{tf}_{k}" for tf in TF for k in ("present","body","upper","lower","width","r3","r12","position")]


def distribution(x,ix):
    out={}
    for j,key in enumerate(schema()):
        a=x[ix,j]
        out[key]=[float(a.mean()),float(a.std()),*np.percentile(a,[0,1,50,99,100]).tolist(),
                  float((abs(a)>=8).mean())]
    return out


def prepare(names=NAMES,*,live=None,scaler=None,diagnose=True,persist=True):
    from trl027 import TF,closed_at,features
    from trl034 import clean
    import trl040 as prev
    original=names==NAMES
    names=list(names)
    report={}
    catalog={}
    bars={}
    live_mode=live is not None
    if live_mode:
        origin,stop,feed=live
        bars={n:v["M5"] for n,v in feed.items() if v.get("M5") is not None}
        names=[n for n in names if n in bars and len(bars[n])>=12]
    else:
        origin,stop=START,LIMIT
        for n in NAMES:
            r=archive(n,"M5")
            bars[n]=clean(r[r["time"]<stop])
        if not original:
            for n in names:
                with np.load(OUT/f"{n}-fx.npz") as f: bars[n]=f["M5"]
    cross=basket(bars,origin,stop)
    size=sum(len(bars[n]) for n in names)
    x=np.empty((size,106),np.float32)
    y=np.empty((size,2,5),np.float32)
    ts=np.empty(size,np.int64)
    valid=np.empty(size,bool)
    meta={}
    offset=0
    masks=np.zeros((size,10),bool) if diagnose else None
    for n in names:
        r=bars[n]
        t=r["time"]+300
        v=dict(CAT[n])
        src={}
        fxvalid=np.ones(len(t),bool)
        if live_mode:
            src=feed[n].copy()
            if n not in NAMES:
                fxvalid=currency_context(n,v,bars,t)
        elif original:
            for tf in TF:
                a=archive(n,tf)
                if a is not None:
                    src[tf]=a[closed_at(a["time"],tf)<=stop]
        else:
            with np.load(OUT/f"{n}-fx.npz") as f: src=dict(f)
            fxvalid=currency_context(n,v,bars,t)
        if diagnose:
            masks[offset:offset+len(r)]=features(n,v,r,cross,sources=src,origin=origin)[0][:,26::8]
        if not live_mode:
            p=OUT/f"{n}-context.npz"
            if p.exists():
                with np.load(p) as context:
                    for tf in context.files:
                        src[tf]=np.concatenate((context[tf],src[tf])) if tf in src else context[tf]
            if original or (OUT/f"{n}-minutes.json").exists():
                src["M1"]=minutes(n)
                if diagnose: print(n,len(src['M1']),flush=True)
        z,target,_,vol,cost=features(n,v,r,cross,sources=src,origin=origin,strict=True)
        ok=(np.arange(len(r))>=11)&(z[:,25]==1)&fxvalid
        if not live_mode and original:
            # Closed prefixes use the same path as live inference, including rolling cross.
            closed={k:closed_at(a['time'],k) for k,a in src.items() if a is not None}
            for j in np.flatnonzero(ok&(t>=CAL))[::4096]:
                tail=r[max(0,j-149):j+1]
                prefix={}
                for k,a in src.items():
                    if a is not None:
                        end=np.searchsorted(closed[k],t[j],side="right")
                        prefix[k]=a[max(0,end-100):end]
                parity=features(n,v,tail,cross,sources=prefix,origin=origin,strict=True)[0]
                np.testing.assert_allclose(z[j-11:j+1],parity[-12:],atol=1e-5,rtol=1e-5)
        sl=slice(offset,offset+len(r))
        x[sl],y[sl],ts[sl],valid[sl]=z,target,t,ok
        catalog[n]=v
        meta[n]=(offset,vol,cost,src.get("M1"))
        row=dict(first=int(t[0]-300),last=int(t[-1]),rows=len(t),eligible=int(ok.sum()),
                 insufficient=int((~ok).sum()),gaps=int(sum(np.diff(t)!=300)))
        for key,a,b in (("fit",START,FIT),("replay",CAL,LIMIT),("context",origin,stop+1)):
            mask=ok&(t>=a)&(t<b)
            row[key]=dict(n=int(mask.sum()),**{tf:int(z[mask,26+8*j].sum()) for j,tf in enumerate(TF)})
        if not live_mode:
            info=json.loads((OUT/f"{n}-minutes.json").read_bytes())
            row.update(ticks=sum(a[4] for a in info["windows"]),native_check=info["overlap"],
                       added=info["added"],oldest=info["oldest"])
        report[n]=row
        offset+=len(r)
    if scaler is None:
        scaler=stats(x,valid&(ts<FIT))
    split="live" if live_mode else "main" if original else "cross"
    if persist and (not live_mode or original): dump(OUT/f"{split}-coverage.json",report)
    if diagnose:
        parent=prev.parent()
        baseline=prev.prepare(parent)
        if str(np.load(ROOT/"045/multi.npz")["identity"])!=prev.digest(baseline[3].tobytes()):
            raise ValueError("EXP-045 features")
        if list(baseline[0])!=names or not np.array_equal(baseline[-2],ts) or not np.array_equal(baseline[-1],valid):
            raise ValueError("EXP-045 alignment")
        dump(OUT/"availability.json",{tag:dict(n=int(ix.sum()),before=masks[ix].sum(0,dtype=float).tolist(),
             after=x[ix,26::8].sum(0,dtype=float).tolist()) for tag,ix in
             (("fit",valid&(ts<FIT)),("replay",valid&(ts>=CAL)&(ts<LIMIT)))})
        dist={}
        for tag,ix in (("fit",valid&(ts<FIT)),("replay",valid&(ts>=CAL)&(ts<LIMIT))):
            dist[tag+"_before"]=distribution(baseline[3][ix],slice(None))
        dump(OUT/"before.json",dist)
    for start in range(0,len(x),32768):
        sl=slice(start,start+32768)
        x[sl]=scale(x[sl],*scaler)
    if diagnose:
        dump(OUT/"after.json",dict(fit=distribution(x,valid&(ts<FIT)),replay=distribution(x,valid&(ts>=CAL)&(ts<LIMIT))))
    data=(catalog,{n:bars[n] for n in names},meta,x,y,ts,valid)
    df,ctx=prev.features(data,origin,stop)
    print(split,"rows",len(ts),"eligible",len(df),flush=True)
    return data,df,ctx,scaler


def currency_context(n,v,bars,t):
    """As-of quotes on closed M5. Never substitute today's currency value."""
    fx=json.loads((OUT/f"{n}-fx.json").read_bytes())
    valid=np.ones(len(t),bool)
    def quote(name):
        r=bars[name]
        j=np.searchsorted(r["time"]+300,t,side="right")-1
        valid[:] &= (j>=0)&(r["time"][j]+300==t)
        b=r["close"][j.clip(min=0)]
        a=b+r["spread"][j.clip(min=0)]*CAT[name]["trade_tick_size"]
        return b,a
    f=-convert(-1.,fx["profit_route"],quote)
    convert(-1.,fx["margin_route"],quote)  # Require synchronized margin quotes too.
    v.update(usd_base=False,commission=3.5 if v["path"].startswith("Forex") or "Metals" in v["path"] else 0,
             margin_ratio=fx["ratio"],conversion=1/f,fx=fx)
    v["charge"]=2*v["commission"]/v["trade_contract_size"]/f
    return np.convolve(valid.astype(int),np.ones(12,int),'full')[:len(t)]==12


def metrics(z,y):
    from trl038 import probabilities
    p=probabilities(z)
    i=y[:,0].astype(int)
    a=p.argmax(1)
    cm=np.bincount(3*i+a,minlength=9).reshape(3,3)
    r=cm.diagonal()/np.maximum(cm.sum(1),1)
    pr=cm.diagonal()/np.maximum(cm.sum(0),1)
    key=(10*p.max(1)).astype(int).clip(max=9)
    ece=sum(abs(float((a[j]==i[j]).sum())-float(p[j].max(1).sum())) for k in range(10)
            if (j:=key==k).any())/max(1,len(a))
    return dict(count=len(i),truth=cm.sum(1).tolist(),pred=cm.sum(0).tolist(),matrix=cm.tolist(),
                precision=pr.tolist(),recall=r.tolist(),f1=(2*r*pr/np.maximum(1e-12,r+pr)).tolist(),
                mean=p.mean(0).tolist(),balanced=float(r.mean()),brier=float(((p-np.eye(3)[i])**2).sum(1).mean()),
                mae=float(abs(z[:,3:5]-y[:,1:3]).mean()),ece=ece)


def fit():
    import trl040 as prev
    from trl027 import Shared,torch,nn
    from trl038 import packed
    from trl035 import read,digest
    if (OUT/"candidate.pt").exists():
        raise FileExistsError("EXP-046 already trained")
    start=time.monotonic()
    torch.manual_seed(27)
    data,df,context,scaler=prepare()

    x=data[3]
    identity=digest(x.tobytes())
    y,due=prev.targets(data,df)
    print("prepared targets",len(df),flush=True)
    net=prev.Economic({"net":Shared(106).state_dict()})
    opt=torch.optim.AdamW(net.parameters(),lr=.001)
    X=torch.from_numpy(x).cuda()
    ctx=torch.from_numpy(context).cuda()
    Y=torch.from_numpy(y).cuda()
    offsets=torch.arange(-11,1,device="cuda")
    idx=torch.as_tensor(df.g.copy(),device="cuda")
    def forward(ids,alter=False):
        a=idx[torch.as_tensor(ids,device="cuda")][:,None]+offsets
        batch=X[a]
        if alter:
            # Remove only availability recovered since EXP-045.
            for j in range(26,106,8):
                mask=oldmask[a,(j-26)//8]
                batch[:,:,j:j+8]*=mask[:,:,None]
        return net(batch,ctx[a])
    def epoch(ids,mask,train):
        net.train(train)
        total=grad=0.
        count=0
        with torch.set_grad_enabled(train):
            for begin in range(0,len(ids),2048):
                rows=ids[begin:begin+2048]
                z=forward(rows)
                target=Y[torch.as_tensor(rows,device="cuda")]
                take=torch.as_tensor(mask[rows],device="cuda")
                ce=nn.functional.cross_entropy(z[:,:,:3].flatten(0,1),target[:,:,0].long().flatten(),reduction="none").view_as(take)
                reg=nn.functional.smooth_l1_loss(z[:,:,3:],target[:,:,1:],reduction="none")
                value=ce+reg[:,:,:2].mean(2)+.5*reg[:,:,2:].mean(2)
                loss=(value*take).sum()/take.sum()
                if train:
                    opt.zero_grad(set_to_none=True)
                    loss.backward()
                    grad+=float(nn.utils.clip_grad_norm_(net.parameters(),1.,error_if_nonfinite=True))
                    opt.step()
                count+=int(take.sum())
                total+=float(loss.detach())*int(take.sum())
        return total/max(1,count),grad/max(1,math.ceil(len(ids)/2048))
    def ordered(mask):
        j=np.flatnonzero(mask.any(1))
        return j[np.argsort(df.t[j],kind="stable")]
    train=(df.t[:,None]<FIT)&(due<FIT)
    val=(df.t[:,None]>=FIT)&(due<MON)
    tr,va=ordered(train),ordered(val)
    if not len(tr) or not len(va): raise ValueError("Empty split")
    def checkpoint(path,epoch_id):
        state=dict(schema=schema(),version=46,identity=identity,mu=scaler[0],std=scaler[1],
                   epoch=epoch_id,net=net.state_dict(),opt=opt.state_dict())
        save(OUT/path,packed(state))
    def restore(path):
        state=read(OUT/path)
        if state["identity"]!=identity or state["schema"]!=schema():
            raise ValueError("Schema mismatch")
        net.load_state_dict(state["net"])
        opt.load_state_dict(state["opt"])
    best=float("inf")
    curve=[]
    for e in range(1,101):
        a,g=epoch(tr,train,True)
        b,_=epoch(va,val,False)
        if not np.isfinite(a+b): raise ArithmeticError("Nonfinite loss")
        curve.append([e,a,b,g,time.monotonic()-start])
        if b<best-.001:
            best=b
            chosen=e
            checkpoint("best.pt",e)
        print("epoch",curve[-1],chosen,flush=True)
        if e-chosen>=10: break
    restore("best.pt")
    oldmask=np.zeros((len(x),10),bool)
    from trl027 import TF,closed_at
    for n,r in data[1].items():
        off=data[2][n][0]
        t=r["time"]+300
        for j,k in enumerate(TF):
            a=archive(n,k)
            if a is None:continue
            end=closed_at(a["time"],k)
            ii=np.searchsorted(end,t,side="right")-1
            oldmask[off:off+len(t),j]=(ii>=0)&(t-end[ii]<=(TF[k]*60 or 32*DAY))
    oldmask=torch.from_numpy(oldmask).cuda()
    take=df.t>=INC
    z=np.empty((take.sum(),7,7),np.float32)
    masked=np.empty_like(z)
    positions=np.cumsum(take)-1
    hashes=[]
    net.eval()
    with torch.no_grad():
        memory=forward(tr[:1024]).cpu()
    states=[]
    prog=0
    for day in range(MON,LIMIT,DAY):
        if day>=INC:
            states.append({k:v.detach().cpu().clone() for k,v in net.state_dict().items()})
            ids=np.flatnonzero((df.t>=day)&(df.t<day+DAY))
            net.eval()
            with torch.no_grad():
                for j in range(0,len(ids),2048):
                    rows=ids[j:j+2048]
                    z[positions[rows]]=forward(rows).cpu().numpy()
                    masked[positions[rows]]=forward(rows,True).cpu().numpy()
            hashes.append(digest(z[positions[ids]].tobytes()))
        valid=(due>=day)&(due<day+DAY)&(df.t[:,None]>=MON)
        rows=ordered(valid)
        if len(rows):
            epoch(rows,valid,True)
            prog+=int(valid.sum())
    save(OUT/"dated.pt",packed(states))
    checkpoint("candidate.pt",chosen)
    net.eval()
    with torch.no_grad():
        final=forward(tr[:1024]).cpu()
        restore("candidate.pt")
        assert torch.equal(final,forward(tr[:1024]).cpu())
    study=dict(curve=curve,best=chosen,fit=train.sum(0).tolist(),monitor=val.sum(0).tolist(),
               progressive=prog,trained_steps=int(next(iter(opt.state.values()))["step"]),
               gpu_peak=torch.cuda.max_memory_allocated(),seconds=time.monotonic()-start,
               monitor_end=epoch(va,val,False)[0],forecasts=hashes,
               memory_before=metrics(memory.numpy()[:,1],y[tr[:1024],1]),
               memory_after=metrics(final.numpy()[:,1],y[tr[:1024],1]))
    dump(OUT/"fit.json",study)
    print("trained",chosen,prog,study["seconds"],flush=True)
    np.savez_compressed(OUT/"forecast.npz",corrected=z,masked=masked,identity=identity)


def additional():
    return [n for n in CROSS if not json.loads((OUT/f"{n}-fx.json").read_bytes())["reason"]]


def exchange_quotes():
    from trl027_eval import Quotes
    class CrossQuotes(Quotes):
        def convert(self,legs,value,stamp):
            def pair(name):
                day=int(stamp)//DAY
                if name not in self.cache or self.cache[name][0]!=day:
                    self.get(name,day*DAY,day*DAY+1)
                if name not in self.cache or self.cache[name][0]!=day:
                    raise LookupError(name)
                a=self.cache[name][1]
                ms=int(stamp*1000)
                k=np.searchsorted(a["time_msc"],ms,side="right")-1
                if k<0 or ms-a["time_msc"][k]>60000 or not 0<a["bid"][k]<=a["ask"][k]:
                    raise LookupError(name)
                return a["bid"][k],a["ask"][k]
            return float(convert(value,legs,pair))
    return CrossQuotes


def month_report():
    import csv
    rows=[]
    for n in NAMES+additional():
        a=minutes(n)
        if n in NAMES:
            m5=archive(n,"M5")
        else:
            with np.load(OUT/f"{n}-fx.npz") as f: m5=f["M5"]
        if a is None:
            a=np.empty(0,m5.dtype)
        info=json.loads((OUT/f"{n}-minutes.json").read_bytes())
        for month in range(1,10):
            start=int(np.datetime64(f"2026-{month:02}-01","s").astype(int))
            end=min(LIMIT,int(np.datetime64(f"2026-{month+1:02}-01","s").astype(int)))
            stamps=m5["time"][(m5["time"]>=start)&(m5["time"]<end)]+300
            j=np.searchsorted(a["time"],stamps-60)
            count=int(((j<len(a))&(a["time"][np.minimum(j,len(a)-1)]==stamps-60)).sum()) if len(a) else 0
            rows.append([n,month,len(stamps),count,len(stamps)-count,*info["overlap"]])
    with (OUT/"periods.csv").open("w",newline="") as f:
        writer=csv.writer(f)
        writer.writerow("symbol month m5 m1_exact missing overlap ohlc tick_volume spread".split())
        writer.writerows(rows)


def live_feed(begin,stop,*,names=NAMES,terminal=None):
    from trl027 import TF,closed_at
    from trl034 import clean
    from trl038 import recent
    m=terminal or connect()
    try:
        feed={}
        for n in names:
            row={}
            for tf,v in TF.items():
                span=(v*60 or 32*DAY)
                start=begin-(150*300 if tf=="M5" else max(45*span,3*DAY) if tf=="M1" else 45*span)
                a=recent(m,n,tf,start,stop,context=True) if tf=="MN1" else m.copy_rates_range(
                    n,getattr(m,"TIMEFRAME_"+tf),start,stop-1)
                if a is None: continue
                a=clean(a[(a["time"]>=start)&(closed_at(a["time"],tf)<=stop)])
                if a is not None:row[tf]=a
            feed[n]=row
        return begin-150*300,stop+1,feed
    finally:
        if terminal is None:m.shutdown()


def restore():
    from trl035 import read
    from trl027 import Shared
    from trl040 import Economic
    s=read(OUT/"candidate.pt")
    if s["schema"]!=schema() or s["version"]!=46:
        raise ValueError("Wrong candidate schema")
    net=Economic({"net":Shared(106).state_dict()})
    net.load_state_dict(s["net"])
    return net.eval(),(s["mu"],s["std"])


def predict(net,data,df,context,ids=None):
    from trl027 import torch
    if ids is None: ids=np.arange(len(df))
    out=[]
    with torch.no_grad():
        for j in range(0,len(ids),2048):
            idx=df.g[ids[j:j+2048],None]+np.arange(-11,1)
            out.append(net(torch.from_numpy(data[3][idx]).cuda(),torch.from_numpy(context[idx]).cuda()).cpu().numpy())
    return np.concatenate(out)


def comparison(extra=False):
    import trl040 as prev
    from trl035 import digest
    net,scaler=restore()
    names=additional() if extra else NAMES
    data,df,ctx,_=prepare(names,scaler=scaler,diagnose=False)
    df=df[df.t>=INC]
    y,due=prev.targets(data,df)
    cats=[prev.ev.group(data[0][n]) for n in names]
    categories=[sorted(set(cats)).index(c) for c in cats]
    remaining=prev.schedule(df,names)
    if extra:
        # Fixed post-replay weights are never evaluated on earlier dates.
        from trl035 import read
        states=read(OUT/"dated.pt")
        out=np.full((len(df),7,7),np.nan,np.float32)
        for day,weights in zip(range(INC,LIMIT,DAY),states,strict=True):
            ids=np.flatnonzero(df.day==day//DAY)
            if len(ids):
                net.load_state_dict(weights)
                out[ids]=predict(net,data,df,ctx,ids)
        if not np.isfinite(out).all(): raise ValueError("Missing daily weights")
        run_cases(data,df,y,due,{"cross":out},categories,remaining)
        return
    with np.load(OUT/"forecast.npz") as f:
        if str(f["identity"])!=digest(data[3].tobytes()): raise ValueError("Feature mismatch")
        b,masked=f["corrected"],f["masked"]
    a=np.load(ROOT/"045/multi.npz")["D"]
    if a.shape!=b.shape: raise ValueError("Decision alignment")
    study={"A":a,"B":b,"paired":masked}
    run_cases(data,df,y,due,study,categories,remaining)


def run_cases(data,df,y,due,study,categories,remaining):
    import trl040 as prev
    names=list(data[0])
    hashes={}
    for tag,z in study.items():
        if tag=="paired":
            df=df.copy()
            for i,n in enumerate(names):
                ix=np.flatnonzero(df.s==i)
                df.m1[ix[~np.isin(df.t[ix]-60,archive(n,"M1")["time"])]]=0
        score=np.full(len(df),-np.inf)
        chosen=np.zeros(len(df),int)
        side=np.zeros(len(df),int)
        rows=dict(report=[],names=names,cat=data[0],depth={n:len(r) for n,r in data[1].items()})
        measures={}
        signals=[]
        for k,h in enumerate(prev.H):
            valid=(df.t>=CAL)&(due[:,k]<LIMIT)
            measures[h]=metrics(z[valid,k],y[valid,k])
            if tag=="A":continue
            a=prev.calibration(df,h,z[:,k],y[:,k],due[:,k],categories)
            a["status"][(a["status"]==0)&(remaining<h*60)]=10
            a["score"][remaining<h*60]=-np.inf
            take=a["score"]>score
            score[take]=a["score"][take]
            chosen[take]=h
            side[take]=a["side"][take]-1
            signals.append(a)
        dump(OUT/f"{tag}-scores.json",measures)
        print(tag,measures[60],flush=True)
        if tag=="A":continue
        for k,h in enumerate(prev.H):
            a=signals[k]
            selected=chosen==h
            a["status"][(a["status"]==0)&~selected]=11
            prev.diagnostic(rows,df,tag,h,z[:,k],y[:,k],due[:,k],a,selected)
        dump(OUT/f"{tag}-diagnostics.json",rows["report"])
        events,plans=prev.event_book(df,data[0],chosen,side,score)
        dump(OUT/f"{tag}-plans.json",{f"{t}|{n}":v for (t,n),v in plans.items()})
        print(tag,"signals",len(plans),flush=True)
        prev.simulate(tag,events,data,hashes,plans,dest=OUT,quote_type=exchange_quotes())
        del events,signals


def observe():
    """Seal a candidate forecast and re-evaluate dependencies without touching EXP-043."""
    from trl038 import DIR,read,digest,now,synchronized,footprint,packed,transition,END
    from trl040 import H
    net,scaler=restore()
    live=max((read(p) for p in DIR.glob("current*.pt")),key=lambda s:s["serial"])
    blocks={}
    for t,h in live["files"].items():
        p=DIR/f"forecast-{t}.pt"
        if digest(p.read_bytes())!=h: raise ValueError("Invalid seal")
        blocks[t]=read(p)
    m=connect()
    try:
        synchronized(m)
        stop=int(now()//300)*300
        if not stop<END: raise ValueError("Window")
        fresh={n for n in NAMES if (tick:=m.symbol_info_tick(n)) and stop<=tick.time<stop+300}
    finally:
        m.shutdown()
    # The anchored origin keeps the full causal basket invariant across rereads.
    path=OUT/"observation.pt"
    log=read(path) if path.exists() else dict(start=min(blocks),ledger={},changes=[],seals={})
    if not log["start"]<=stop: raise ValueError("Clock rollback")
    data,df,ctx,_=prepare(live=live_feed(log["start"],stop),scaler=scaler,diagnose=False)
    names=list(data[0])
    index={(t,names[s]):j for j,(t,s) in enumerate(zip(df.t,df.s))}
    def fingerprint(j):
        g=df.g[j]
        return digest(data[3][g-11:g+1].tobytes()+ctx[g-11:g+1].tobytes()+
                      np.array([df.price[j],df.vol[j],df.cost[j]]).tobytes())
    ids=[index[stop,n] for n in names if n in fresh and (stop,n) in index]
    if ids and stop not in log["seals"] and not (OUT/f"obs-{stop}.pt").exists():
        z=predict(net,data,df,ctx,np.asarray(ids))
        if not np.isfinite(z).all(): raise ValueError("Nonfinite forecast")
        issue={names[df.s[j]]:dict(fp=fingerprint(j),z=a,price=df.price[j],
               cost=df.cost[j],vol=df.vol[j]) for j,a in zip(ids,z)}
        at=now()
        if stop<=at<stop+300:
            blob=packed(dict(issued=at,items=issue,model=digest((OUT/"candidate.pt").read_bytes())))
            save(OUT/f"obs-{stop}.pt",blob)
            log["seals"][stop]=digest(blob)
    stamp=now()
    for t,h in log["seals"].items():
        block=OUT/f"obs-{t}.pt"
        if digest(block.read_bytes())!=h: raise ValueError("Candidate seal")
        for n,item in read(block)["items"].items():
            j=index.get((t,n))
            if j is None: continue
            changed=item["fp"]!=fingerprint(j)
            r=data[1][n]
            for k,minutes_ahead in enumerate(H):
                o=log["ledger"].setdefault((t,n,k),dict(status="pending"))
                if o["status"] in ("invalid","revoked"): continue
                if changed:
                    o.update(status="revoked" if o["status"]=="stable" else "invalid")
                    log["changes"].append((stamp,t,n,k,"dependency"))
                    continue
                if stop<t+minutes_ahead*60+300: continue
                a=r[df.i[j]+1:df.i[j]+1+minutes_ahead//5]
                ok=np.array_equal(a["time"],np.arange(t,t+minutes_ahead*60,300))
                fp=footprint(a) if ok else None
                if fp and o.get("fp") and o["fp"]!=fp:
                    log["changes"].append((stamp,t,n,k,"target"))
                transition(o,stamp,fp)
                if o["status"]=="stable" and fp:
                    delta=(a["close"][-1]-item["price"])/item["vol"]
                    o["truth"]=1+int(delta>item["cost"])-int(delta<-item["cost"])
    log["checked"]=stamp
    save(path,packed(log))
    print("sealed",log["seals"].keys(),Counter(o["status"] for o in log["ledger"].values()),flush=True)
    paired=[]
    for (t,i,k),o in live["ledger"].items():
        b=blocks[t]
        item=b["items"][i]
        n=item["n"]
        j=index.get((t,n))
        if k!=1 or o["status"]!="stable" or not item["a"] or j is None: continue
        if not t<=b["issued"]<t+300 or o["observed"]<t+3660: raise ValueError("Timing")
        r=data[1][n]
        a=df.i[j]+1
        if footprint(r[a-12:a])!=item["prefix"] or footprint(r[a:a+12])!=o["fp"]: continue
        paired.append((t,i,j))
    if not paired: return
    ids=np.array([j for t,i,j in paired])
    target=np.stack([live["ledger"][t,i,1]["y"] for t,i,j in paired])
    raw=np.stack([blocks[t]["x"][i,-1] for t,i,j in paired])
    old=np.clip((raw-live["mu"])/live["std"],-8,8)
    new=data[3][df.g[ids]]
    report=dict(serial=live["serial"],n=len(ids),before=distribution(old,slice(None)),
                after=distribution(new,slice(None)),availability=raw[:,26::8].mean(0).tolist(),
                clipped=[float((abs(x)>=8).mean()) for x in (old,new)],
                seals=len(log["seals"]),changes=len(log["changes"]))
    for key in ("fixed","adaptive"):
        report[key]=metrics(np.stack([blocks[t][key][i,1] for t,i,j in paired]),target)
    for key,sl in (("candidate",slice(0,0)),("no_m1",slice(98,106)),("no_slow",slice(26,50))):
        saved=data[3][:,sl].copy()
        data[3][:,sl]=0
        report[key]=metrics(predict(net,data,df,ctx,ids)[:,1],target)
        data[3][:,sl]=saved
    if not (OUT/"paired-live.json").exists():
        dump(OUT/"paired-live.json",report)
    print("paired",len(ids),report["clipped"],report["candidate"],flush=True)


def report():
    import csv
    from scipy.stats import binomtest
    from trl027 import TF
    from trl040 import H,summary,gate
    def load(name,root=OUT):
        return json.loads((root/(name+".json")).read_bytes())
    def table(name,rows):
        with (OUT/name).open("w",newline="") as f:
            writer=csv.DictWriter(f,fieldnames=rows[0].keys())
            writer.writeheader()
            writer.writerows(rows)
    old=ROOT/"045"
    records=[]
    overview={}
    for tag in ("A","B","paired","cross"):
        runs=[load("D"+str(k),old) if tag=="A" else load(tag+str(k)) for k in (0,1)]
        plans=load("D-selection",old) if tag=="A" else load(tag+"-plans")
        days=[v for v in runs[1]["daily"].values() if abs(v)>1e-8]
        corrected=min(1.,4*binomtest(sum(v>0 for v in days),len(days),alternative="greater").pvalue) if days else 1.
        passed=gate(*runs,load("trend0",old),load("trend1",old)) and corrected<=.025 and all(
            r["stats"]["net"]>load("A"+str(k),old)["stats"]["net"] and not r["stats"]["missing"]
            and not load("trend"+str(k),old)["stats"]["missing"] for k,r in enumerate(runs))
        for stress,r in enumerate(runs):
            book=r["book"]
            info=overview[tag+str(stress)]=dict(**r["stats"],signals=len(plans),
                long=sum(z["side"]==1 for z in book),short=sum(z["side"]==-1 for z in book),
                traceable=summary([z for z in book if not z["uncertain"]]),
                stress_p4=float(corrected),passed=bool(passed) if tag!="cross" else None)
            for n in list(r["counters"])+["all"]:
                for h in H:
                    trades=[z for z in book if (n=="all" or z["symbol"]==n)
                            and plans[f"{z['entry']}|{z['symbol']}"][0]==h]
                    records.append(dict(case=tag,stress=stress,symbol=n,h=h,**summary(trades)))
            print(tag,stress,len(plans),info["net"],info["n"],flush=True)
    table("attribution.csv",records)
    dump(OUT/"economics.json",overview)
    available=load("availability")
    paired=load("paired-live")
    quality=[]
    for j,k in enumerate(TF):
        for case in ("before","after"):
            fit,replay=[available[key][case][j]/available[key]["n"] for key in ("fit","replay")]
            present=k+"_present"
            historical=load(case)["replay_before" if case=="before" else "replay"]
            live=paired[case]
            frac=paired["availability"][j] if case=="before" else live[present][0]
            quality.append(dict(tf=k,case=case,fit=fit,replay=replay,live=frac,
                 missing_fit=int(available["fit"]["n"]*(1-fit)+.5),
                 missing_replay=int(available["replay"]["n"]*(1-replay)+.5),
                 missing_live=round(paired["n"]*(1-frac)),revised_bars="unknown",
                 available_components=7,mask_shift=live[present][0]-historical[present][0],
                 live_saturation=np.mean([v[-1] for key,v in live.items() if key.startswith(k+"_")]),
                 replay_saturation=np.mean([v[-1] for key,v in historical.items() if key.startswith(k+"_")]),
                 warmup="13 closed" if case=="after" else "partial"))
    table("quality.csv",quality)
    symbols=[]
    for section in ("main","cross"):
        for n,r in load(section+"-coverage").items():
            symbols.append(dict(symbol=n,group=section,first=r["first"],last=r["last"],bars=r["rows"],
                eligible=r["eligible"],DATA_INSUFFICIENT=r["insufficient"],breaks=r["gaps"],
                conversion="original" if section=="main" else str(load(n+"-fx")["profit_route"]),
                ticks_reconstruction=r.get("ticks","not reconstructed"),
                exclusion="M5 continuity" if section=="main" else "M5 continuity or conversion",
                **{tf:r["context"][tf] for tf in TF}))
    table("symbols.csv",symbols)
