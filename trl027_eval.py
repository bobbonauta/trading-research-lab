"""EXP-030 calibration, chronological shared book and diagnostics."""
from collections import Counter, defaultdict
from datetime import datetime, timezone, timedelta
from pathlib import Path
import math, json, hashlib, heapq, sys
import numpy as np
from trl027_data import ROOT, guard, connect, dump, save
from backtest import ForexTick, ForexCostModel, QuantityConstraints, execute_eurusd_ticks
from trl022 import metrics
from trl026 import evaluate as sign_gate

MID=1789516800
OCT=1790812800
UTC=timezone.utc
KEYS="available analyzed LONG SHORT FLAT entries spread risk minimum margin insufficient open correlation edge HOLD EXIT missing_ticks uncertain".split()


def read_inputs(version,cat):
    for n,v in cat.items():
        path=ROOT/(version+"-"+n+".npz")
        if v["reason"] or not path.exists():
            continue
        with np.load(path) as a:
            r=np.load(ROOT/(n+"-M5.npy"),mmap_mode="r")
            ii=a["idx"]
            t=r["time"][ii]+300
            pred=a["pred"][:,1]
            logits=pred[:,:3]
            prob=np.exp(logits-logits.max(1,keepdims=True))
            prob/=prob.sum(1,keepdims=True)
            side=prob.argmax(1)
            key=side*10+np.minimum(9,(prob.max(1)*10).astype(int))
            yield n,v,r,ii,t,pred,prob,side,key,a["y"][:,1],a["cost"],a["vol"]


def calibrate(inputs,cut=MID,validity=None,days=None):
    bins=defaultdict(list)
    for n,v,r,ii,t,pred,prob,side,key,y,cost,vol in inputs:
        nxt=np.minimum(ii+12,len(r)-1)
        good=(t+3600<cut)&(r["time"][nxt]+300==t+3600)
        good &= (t-r["time"][ii-11]==3600) if validity is None else validity[n][ii]
        for i in np.flatnonzero(good):
            bins[int(key[i])].append((int(t[i]//86400),*y[i,:3]))
    table={}
    for k,rows in bins.items():
        a=np.array(rows)
        freq=np.bincount(a[:,1].astype(int),minlength=3)/len(a)
        col=2 if k//10==2 else 3
        vals=np.array([a[a[:,0]==day,col].mean() for day in np.unique(a[:,0])])
        lower=float(vals.mean()-1.96*vals.std(ddof=1)/math.sqrt(len(vals))) if len(vals)>1 else None
        table[k]=[freq.tolist(),lower,len(rows)]
        if days is not None:
            days[k]=len(vals)
    return table


def decisions(inputs,table,start=MID,stop=OCT,validity=None,minutes=None,trace=None):
    events=defaultdict(dict)
    calibration=defaultdict(list)
    for n,v,r,ii,t,pred,prob,side,key,y,cost,vol in inputs:
        m1=minutes.get(n) if minutes is not None else (np.load(ROOT/(n+"-M1.npy"),mmap_mode="r") if "M1" in v["bars"] else None)
        one=np.searchsorted(m1["time"],t-60) if m1 is not None else None
        for i in np.flatnonzero((t>=start)&(t<stop)):
            j=ii[i]; ts=int(t[i])
            ok=ts-r["time"][j-11]==3600 if validity is None else validity[n][j]
            cp,lower,_=table.get(int(key[i]),(None,None,0))
            direction=int(side[i])-1
            raw=direction
            flags=dict(gap=not ok,neutral=not direction,uncalibrated=cp is None,
                       disagreement=cp is not None and np.argmax(cp)!=side[i],
                       no_lower=lower is None,nonpositive=lower is not None and lower<=0,
                       low_return=bool(direction) and pred[i,3 if direction==1 else 4]<=0)
            if any(flags.values()):
                direction=0
            delta=r["close"][j]-r["open"][j-11]
            baseline=int(np.sign(delta)) if abs(delta)>cost[i] else 0
            present=one is not None and one[i]<len(m1) and m1["time"][one[i]]==ts-60
            flags["m1_missing"]=not present
            flags["m1_opposite"]=False
            if present:
                row=m1[one[i]]
                move=row["close"]-row["open"]
                flags["m1_opposite"]=raw*move<0
                if direction*move<0: direction=0
                if baseline*move<0: baseline=0
            if trace is not None:
                trace(n,i,flags,raw,direction,cp)
            if cp is not None and ok and ts+3600<stop and j+12<len(r) and r["time"][j+12]+300==ts+3600:
                truth=np.eye(3)[int(y[i,0])]
                calibration[n].append([float(np.sum((prob[i]-truth)**2)),float(np.sum((np.array(cp)-truth)**2))])
            point=v["trade_tick_size"]
            events[ts][n]=(direction,baseline,float(vol[i]),float(r["close"][j]),ok,
                            float(cost[i]),cp,float(r["spread"][j]*point),int(j))
    return events,{n:[len(a),*np.mean(a,axis=0).tolist()] for n,a in calibration.items()}


class Quotes:
    def __init__(self,m):
        self.m=m
        self.cache={}
        self.hashes={}
        self.shown=set()

    def get(self,n,t,end):
        day=t//86400
        if n not in self.cache or self.cache[n][0]!=day:
            guard(self.m)
            if not self.m.symbol_info(n).visible:
                self.shown.add(n)
            start=datetime.fromtimestamp(day*86400,UTC)
            r=self.m.copy_ticks_range(n,start,start+timedelta(days=1),self.m.COPY_TICKS_ALL)
            if r is None or self.m.last_error()[0]!=1:
                return None
            r=r[r["time_msc"]<(day+1)*86400000]
            if np.any(np.diff(r["time_msc"])<0):
                return None
            self.hashes[n+str(day)]=hashlib.sha256(r.tobytes()).hexdigest()
            self.cache[n]=(day,r)
        r=self.cache[n][1]
        x=r["time_msc"]
        i,j=np.searchsorted(x,[t*1000,end*1000])
        if i>=len(r) or x[i]-t*1000>60000:
            return None
        last=np.searchsorted(x,x[j],side="right") if j<len(r) else len(r)
        a=r[i:last]
        times,idx=np.unique(a["time_msc"],return_index=True)
        return times,np.minimum.reduceat(a["bid"],idx),np.maximum.reduceat(a["ask"],idx)

    def close(self):
        for n in self.shown:
            self.m.symbol_select(n,False)


def group(v):
    return v["path"].split(chr(92))[0]


def simulate(events,cat,bars,quotes,baseline,stress,trail,*,plans=None,trace=None,cutoff=None,capital=10000.,prior_peak=10000.,asof=None):
    counters={n:Counter(dict.fromkeys(KEYS,0)) for n in bars}
    book=[]; active={}; balance=capital; peak=max(balance,prior_peak); dd=0.; maximum=0
    cutoff=OCT if cutoff is None else cutoff
    times=sorted(events)
    future={}; exits={}
    for t in reversed(times):
        for n,e in events[t].items():
            side=e[int(baseline)]
            next_event=future.get(n)
            exits[t,n]=(next_event[2] if next_event and next_event[0]==t+300 and
                        next_event[1]==side and side and next_event[3] else t+300)
            future[n]=(t,side,exits[t,n],e[4])
    def settle(t):
        nonlocal balance,peak,dd
        for n,p in list(active.items()):
            if p["exit"]<=t:
                balance+=p["net"];book.append(p);del active[n]
                counters[n]["EXIT"]+=1
        equity=balance+sum(p["marks"].get(t,0.) for p in active.values())
        peak=max(peak,equity)
        dd=max(dd,1-equity/peak)
        return equity
    previous={}
    def record(n,c):
        if n in previous:
            t,old=previous.pop(n)
            trace[t,n]=next(k for k in ("entries","open","correlation","risk","minimum","spread","margin","insufficient","missing_ticks") if c[k]>old[k])
    for t in times:
        equity=settle(t)
        priority = (lambda pair: -plans.get((t,pair[0]),(0,0))[1]) if plans is not None else None
        for n,e in sorted(events[t].items(),key=priority):
            c=counters[n]
            if trace is not None:
                record(n,c)
                if e[int(baseline)]: previous[n]=(t,c.copy())
            c["available"]+=1
            side=e[int(baseline)]
            if not e[4]:
                c["insufficient"]+=1
                continue
            c["analyzed"]+=1
            c[{1:"LONG",-1:"SHORT",0:"FLAT"}[side]]+=1
            if n in active:
                c["open"]+=1
                if side==active[n]["side"]: c["HOLD"]+=1
                continue
            if not side:
                c["edge"]+=1
                continue
            v=cat[n]; risk=min(10000.,equity)*.001
            deadline = t+60*plans[t,n][0] if plans is not None else exits[t,n]
            end=min(deadline,(t//86400+1)*86400-300,cutoff-300)
            if len(active)>=5 or risk<=0 or risk+sum(p["risk"] for p in active.values())>5*risk+1e-8:
                c["risk"]+=1;continue
            if end<=t:
                c["insufficient"]+=1;continue
            corr=False
            for other in active:
                if group(cat[other])==group(v):
                    corr=True;break
                if other not in events[t]:
                    corr=True;break
                j=events[t][other][-1]
                a=bars[n]["close"][e[-1]-11:e[-1]+1]
                b=bars[other]["close"][j-11:j+1]
                if not abs(np.corrcoef(np.diff(a),np.diff(b))[0,1])<.8:
                    corr=True;break
            if corr:
                c["correlation"]+=1;continue
            p=v["trade_tick_size"]; scale=10**v["digits"]
            d=max(v["trade_stops_level"],math.ceil(2*e[2]/p))
            if e[7]>=d*p:
                c["spread"]+=1;continue
            jpy=v["usd_base"]; size=v["trade_contract_size"]
            step=v["volume_step"];fee=v["commission"]
            fx=v.get("fx")
            if fx:
                try:
                    fx_loss=-quotes.convert(fx["profit_route"],-1.,t)
                    fx_margin=-quotes.convert(fx["margin_route"],-1.,t)
                except LookupError:
                    c["missing_ticks"]+=1
                    continue
            else:
                fx_loss=fx_margin=1.
            if v["volume_min"]*size*d*p*fx_loss/(e[3] if jpy else 1)>risk:
                c["minimum"]+=1;continue
            raw=quotes.get(n,t,end)
            if raw is None:
                c["missing_ticks"]+=1;continue
            ms,bid,ask=raw
            if not 0<bid[0]<=ask[0] or ask[0]-bid[0]>=d*p:
                c["spread"]+=1;continue
            slip=max(1,math.ceil(round((ask[0]-bid[0])/p)/2))
            stop=round(e[3]-side*d*p,v["digits"])
            mark=bid[0] if side==1 else ask[0]
            if side*(mark-stop)<=0 or side*(mark-stop)<v["trade_stops_level"]*p-1e-10:
                c["risk"]+=1;continue
            unit=(abs((ask[0] if side==1 else bid[0])-stop)+4*slip*p)*fx_loss/(max(p,stop-2*slip*p) if jpy else 1)+4*fee/size
            lots=round(min(v["volume_max"],math.floor(risk/unit/size/step)*step),8)
            if lots<v["volume_min"]:
                c["minimum"]+=1;continue
            q=round(lots*size,8)
            margin=q*(1 if jpy else ask[0]+2*slip*p)*v["margin_ratio"]
            if fx:
                margin=q*fx_margin*v["margin_ratio"]*(ask[0]+2*slip*p if fx["mode"]==2 else 1.)
            if margin+sum(p0["margin"] for p0 in active.values())>=equity:
                c["margin"]+=1;continue
            mult=2 if stress else 1
            ticks=[];bad=False
            for k,stamp in enumerate(ms):
                if (k and stamp-ms[k-1]>60000) or not 0<bid[k]<=ask[k]:
                    bad=True;break
                ticks.append(ForexTick.from_mt5(datetime.fromtimestamp(int(stamp)/1000,UTC),
                           bid[k],ask[k],digits=v["digits"],continuous=True))
            at=datetime.fromtimestamp(t,UTC)
            costs=ForexCostModel(0,slip*mult,fee*100000/size*mult,p)
            try:
                trade=execute_eurusd_ticks(ticks,signal_close=at,exit_close=datetime.fromtimestamp(end,UTC),
                    side="BUY" if side==1 else "SELL",quantity=q,stop=stop,costs=costs,
                    rules=QuantityConstraints(round(v["volume_min"]*size,8),round(step*size,8),v["volume_max"]*size),
                    tick_size=p,min_stop_ticks=v["trade_stops_level"],max_gap=timedelta(seconds=60),
                    equity_usd=equity,leverage=1/v["margin_ratio"],rollovers=(),zero_spread_confirmed=True,
                    trailing_ticks=d if trail else None,usd_base=jpy,decision_minutes=5,
                    conversion=(lambda amount,at: quotes.convert(fx["profit_route"],amount,at.timestamp())) if fx else None,
                    margin_usd=margin if fx else None)
            except LookupError:
                trade=None
            except ValueError as ex:
                if str(ex)!="incomplete tick path": raise
                trade=None
            if asof and not trade and not bad and asof<end+60 and asof-ms[-1]/1000<=60:
                # The last tick is not a fill. Retain the open position only for
                # this provisional view. Rebuild it from the same sealed events.
                finish=end+60
                net=total=None
            elif trade:
                finish=datetime.fromisoformat(trade.exit.fill_session).timestamp()
                net=trade.net_pnl;total=trade.total_costs
                if abs(trade.gross_pnl-net-total)>1e-7: raise ArithmeticError
            else:
                c["uncertain"]+=1
                k=min(len(ticks),len(ms)-1)
                finish=min(end,ms[k]/1000)
                adverse=side*((bid[k] if side==1 else ask[k])-(ask[0] if side==1 else bid[0]))
                total=2*lots*fee*mult+2*q*slip*p*mult*fx_loss/(bid[k] if jpy else 1)
                net=min(-risk,adverse*q*fx_loss/(bid[k] if jpy else 1)-total)
            marks={}
            for u in range(t+300,end+1,300):
                if u>=finish or (asof and u>asof): break
                k=max(0,np.searchsorted(ms,u*1000,side="right")-1)
                val=q*(side*((bid[k] if side==1 else ask[k])-(ask[0] if side==1 else bid[0]))-slip*p*mult)
                if fx:
                    try:
                        val=quotes.convert(fx["profit_route"],val,u)
                    except LookupError:
                        val=-risk
                        c["missing_ticks"]+=1
                marks[u]=float(val/(ask[k] if jpy and val>0 else bid[k] if jpy else 1)-lots*fee*mult)
            active[n]=dict(symbol=n,day=at.date().isoformat(),entry=t,exit=float(finish),side=side,
                 seconds=float((asof if net is None else finish)-ms[0]/1000),
                 net=None if net is None else float(net),gross=None if net is None else float(net+total),
                 costs=None if total is None else float(total),
                 risk=float(q*unit),margin=float(margin),uncertain=not trade,marks=marks,
                 stop=bool(trade and trade.exit.reason=="tick_stop"),trend=baseline,dd=0.)
            if net is not None and net < -q*unit-1e-8:
                active[n]["breach_reason"]=("uncertain path penalty" if not trade else
                    "stop overshoot" if active[n]["stop"] else "exit price or conversion")
                active[n]["excess"]=-net-q*unit
            c["entries"]+=1;maximum=max(maximum,len(active))
    for n in list(previous): record(n,counters[n])
    settle(asof or cutoff)
    stats=metrics(book);stats["dd"]=dd
    daily=Counter();groups=defaultdict(Counter)
    for z in book:
        z.pop("marks")
        daily[z["day"]]+=z["net"]
        for key in (z["symbol"],str(z["side"]),z["day"][:7],"hour"+str(z["entry"]//3600%24)):
            groups[key]["n"]+=1;groups[key]["net"]+=z["net"]
    vals=np.array(list(daily.values()))
    ratio=lambda den:float(vals.mean()/den) if den>0 else None
    prof=[v["net"] for k,v in groups.items() if k in cat and v["net"]>0]
    stats.update(active_days=len(vals),max_positions=maximum,uncertain=sum(z["uncertain"] for z in book),
        breaches=sum(z["net"]< -z["risk"]-1e-8 for z in book),
        avg_R=float(np.mean([z["net"]/z["risk"] for z in book])) if book else None,
        sharpe=ratio(vals.std(ddof=1)) if len(vals)>1 else None,
        sortino=ratio(np.sqrt(np.mean(np.minimum(vals,0)**2))) if len(vals) else None,
        concentration=max(prof)/sum(prof) if prof else None)
    return dict(active=active,peak=peak,stats=stats,counters=counters,distribution=groups,daily=daily,book=book)


def evaluate():
    version=json.loads((ROOT/"progress.json").read_bytes())["version"]
    cat=json.loads((ROOT/"catalog.json").read_bytes())
    inputs=list(read_inputs(version,cat))
    table=calibrate(inputs)
    events,cal=decisions(inputs,table)
    dump(ROOT/"calibration.json",dict(version=version,table=table,brier=cal))
    bars={x[0]:x[2] for x in inputs}
    if all((ROOT/f"{version}-{mode}{i}.json").exists()
           for mode in ("benchmark","fixed","trailing") for i in range(2)):
        return
    m=connect();quotes=Quotes(m)
    try:
        for mode in ("benchmark","fixed","trailing"):
            for stress in (False,True):
                file=ROOT/(version+"-"+mode+str(int(stress))+".json")
                if file.exists(): continue
                print(mode,stress,flush=True)
                result=simulate(events,cat,bars,quotes,mode=="benchmark",stress,mode=="trailing")
                dump(file,result)
                print(result["stats"],flush=True)
                dump(ROOT/"tick-hashes.json",quotes.hashes)
    finally:
        quotes.close();m.shutdown()


if __name__=="__main__":
    evaluate()
