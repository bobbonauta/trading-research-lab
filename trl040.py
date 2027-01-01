"""EXP-045. One private campaign, shared EXP-044 archive and tick engine."""
import json
import math
from collections import Counter
import numpy as np
from scipy.ndimage import maximum_filter1d, minimum_filter1d
from trl039 import (prepare, replay, signals, read, digest, STATE, PARENT, ROOT,
                    INC, CAL, LIMIT, DAY, torch, nn, model, ev, gate, connect)
from trl027_data import reason, dump
from trl027_audit import sessions
from trl038 import DIR, probabilities
from trl027 import rolling, lag
from trl022 import metrics

OUT = ROOT / "045"
H = (15, 60, 30, 120, 240, 480, 1440)
DAY0 = INC//DAY
NAMES = ("SHORT", "FLAT", "LONG")


def audit():
    m = connect()
    old = json.loads((ROOT/"catalog.json").read_bytes())
    rows = []
    try:
        if m.terminal_info().trade_allowed:
            raise RuntimeError("Algo trading enabled")
        for v in m.symbols_get():
            n = v.name
            c = old.get(n, {})
            why = reason(v)
            row = dict(symbol=n, category=v.path.split(chr(92))[0], excluded=why,
                       depth=c.get("depth") or [])
            rows.append(row)
            if why:
                continue
            if any(c.get(k) != getattr(v,k) for k in
                   "trade_tick_size trade_contract_size trade_stops_level currency_profit volume_min volume_max volume_step".split()):
                row["excluded"] = "contract changed"
                continue
            if not c.get("depth") or c["depth"][1] >= CAL or c["reason"]:
                row["excluded"] = "no development history"
                continue
            tv = v.trade_contract_size*v.trade_tick_size
            expected = tv/v.ask if c["usd_base"] else tv
            fee = 3.5 if v.path.startswith("Forex") or "Metals" in v.path else 0
            if (not np.isclose(v.trade_tick_value, expected, rtol=.002)
                    or fee != c["commission"] or not 0 < v.bid <= v.ask):
                raise ValueError(("cost check",n,expected,v.trade_tick_value))
            row.update(point=v.point, tick=v.trade_tick_size, tick_usd=v.trade_tick_value,
                       size=v.trade_contract_size, fee_side=fee, swap_mode=v.swap_mode,
                       long_swap=v.swap_long, short_swap=v.swap_short, triple=v.swap_rollover3days)
        print("catalog",Counter(r["excluded"] for r in rows),flush=True)
        dump(OUT/"inventory.json",rows)
    finally:
        m.shutdown()


def simulate(tag, events, data, hashes, plans=None, *, dest=OUT, quote_type=ev.Quotes):
    cat,bars = data[:2]
    m = connect()
    old = ev.OCT
    ev.OCT = LIMIT
    try:
        for stress in (0,1):
            q = quote_type(m)
            result = ev.simulate(events, cat, bars, q, tag=="trend", bool(stress), False, plans=plans)
            if any(hashes.get(k,h)!=h for k,h in q.hashes.items()):
                raise ValueError("Tick revision between cases")
            hashes.update(q.hashes)
            s = result["stats"]
            if abs(s["net"]+s["costs"]-s["gross"])>1e-6:
                raise ArithmeticError("Costs")
            s["missing"] = sum(c["missing_ticks"] for c in result["counters"].values())
            print(tag,stress,s,flush=True)
            dump(dest/f"{tag}{stress}.json",result)
            dump(dest/("ticks.json" if tag in ("A","B","trend") else tag+"-ticks.json"), hashes)
    finally:
        ev.OCT=old
        m.shutdown()


def parent():
    if digest(STATE.read_bytes()) != PARENT:
        raise ValueError("Parent hash")
    s=read(STATE)
    if s["stream"]["next"]!=INC:
        raise ValueError("Wrong cutoff")
    return s


def controls():
    OUT.mkdir(exist_ok=True)
    audit()
    s=parent()
    data=prepare(s)
    inventory=json.loads((OUT/"inventory.json").read_bytes())
    if set(data[0])!={r["symbol"] for r in inventory if not r["excluded"]}:
        raise ValueError("Review changed universe before comparison")
    fixed,adaptive=replay(s,data)
    a,table=signals(data,fixed)
    b,_=signals(data,adaptive,table)
    # Private, development-only predictions reused by C. No checkpoint.
    valid=data[-1] & (data[-2]>=INC) & (data[-2]<LIMIT)
    np.savez_compressed(OUT/"controls.npz",A=fixed[valid],B=adaptive[valid],
                        identity=digest(data[3].tobytes()))
    hashes={}
    simulate("A",a,data,hashes)
    simulate("B",b,data,hashes)
    simulate("trend",a,data,hashes)

def features(data,begin=INC,limit=LIMIT):
    """Regime inputs at decision close. Last column codes the reporting group."""
    cat,bars,meta,x,y,ts,valid=data
    extra=np.zeros((len(x),10),np.float32)
    rows=[]
    for number,(n,r) in enumerate(bars.items()):
        off,vol,cost,m1=meta[n]
        t=r["time"]+300
        p=cat[n]["trade_tick_size"]
        c=r["close"]
        spread=p*r["spread"]
        slip=2*np.maximum(1,np.ceil(r["spread"]/2))*p
        commission=2*cat[n]["commission"]/cat[n]["trade_contract_size"]*(c if cat[n]["usd_base"] else np.ones(len(c)))
        if "charge" in cat[n]:
            commission=cat[n]["charge"]
        if not np.allclose(spread+commission+slip,cost):
            raise ArithmeticError(n)
        ticks=r["tick_volume"]
        v=vol/rolling(vol,96)
        trend=(c-lag(c,12))/vol
        direction=np.sign(trend)*(np.abs(trend)>1)
        accel=(c-2*lag(c,3)+lag(c,6))/vol
        thin=ticks < .5*rolling(ticks,48)
        wide=spread>2*np.maximum(p,rolling(spread,48))
        change=vol/lag(vol,6)-1
        high=v>=1
        regime=(direction+1)*2+high
        extra[off:off+len(r)]=np.clip(np.column_stack([
            direction,high,v-1,change,accel,np.sign(trend)*accel,thin,wide,
            (t%DAY)//28800-1,regime]),-8,8)
        j=np.flatnonzero(valid[off:off+len(r)] & (t>=begin) & (t<limit))
        move=np.zeros(len(j))
        if m1 is not None:
            k=np.searchsorted(m1["time"],t[j]-60)
            k=np.minimum(k,len(m1)-1)
            move=np.where(m1["time"][k]==t[j]-60,m1["close"][k]-m1["open"][k],0.)
        rows.append(dict(s=np.full(len(j),number),i=j,g=off+j,t=t[j],regime=regime[j].astype(int),
            thin=thin[j],wide=wide[j],vol=vol[j],cost=cost[j]/vol[j],spread=spread[j]/vol[j],
            fee=commission[j]/vol[j],slip=slip[j]/vol[j],m1=np.sign(move).astype(int),
            price=c[j],tick=np.full(len(j),p),day=t[j]//DAY))
    df=np.rec.fromarrays([np.concatenate([r[k] for r in rows]) for k in rows[0]],names=list(rows[0]))
    return df,extra[:,:9]


def targets(data,df):
    # Precompute outcomes separately. No eligibility bit enters prediction or selection.
    y=np.zeros((len(df),len(H),5),np.float32)
    due=np.full(y.shape[:2],LIMIT+DAY,np.int64)
    for number,n in enumerate(data[1]):
        ix=np.flatnonzero(df.s==number)
        r=data[1][n]
        j=df.i[ix]
        c=r["close"]
        t=r["time"]+300
        cost=df.cost[ix]
        vol=df.vol[ix]
        for k,h in enumerate(H):
            w=h//5
            end=np.minimum(j+w,len(r)-1)
            ok=(t[end]-t[j]==h*60)
            due[ix[ok],k]=t[end[ok]]+300
            delta=(c[end]-c[j])/vol
            hi=maximum_filter1d(r["high"],w,origin=(w-1)//2)[end]
            lo=minimum_filter1d(r["low"],w,origin=(w-1)//2)[end]
            y[ix,k]=np.stack([1+(delta>cost).astype(int)-(delta < -cost).astype(int),
                               delta-cost,-delta-cost,(hi-c[j])/vol,(c[j]-lo)/vol],1)
    return y,due


class Economic(nn.Module):
    """Extend the existing Shared layer without replacing its two outputs."""
    def __init__(self,parent):
        super().__init__()
        self.base=model(parent)
        self.context=nn.Linear(9,106,bias=False,device="cuda")
        nn.init.zeros_(self.context.weight)
        self.more=nn.Linear(32,35,device="cuda")
        with torch.no_grad():
            for i,h in enumerate(H[2:]):
                j=min(range(2),key=lambda j:abs(math.log(h/H[j])))
                for z in ("weight","bias"):
                    getattr(self.more,z)[7*i:7*i+7].copy_(getattr(self.base.head,z)[7*j:7*j+7])

    def forward(self,x,context):
        last=self.base.gru(x+self.context(context))[1][-1]
        return torch.cat((self.base.head(last),self.more(last)),1).reshape(-1,len(H),7)


def train(s,data,df,y,due,context):
    torch.manual_seed(27)
    net=Economic(s)
    opt=torch.optim.AdamW(net.base.parameters(),lr=.001)
    opt.load_state_dict(s["opt"])
    opt.add_param_group(dict(params=[*net.more.parameters(),*net.context.parameters()]))
    x=torch.from_numpy(data[3]).cuda()
    # Context is constructed from closed bars, including the pre-window history.
    ctx=torch.from_numpy(context).cuda()
    offsets=torch.arange(-11,1,device="cuda")
    idx=torch.as_tensor(df.g.copy(),device="cuda")
    row=torch.arange(2048,device="cuda")
    def run(j):
        a=idx[torch.as_tensor(j,device="cuda")][:,None]+offsets
        return net(x[a],ctx[a])
    out=np.full((len(df),len(H),7),np.nan,np.float32)
    issued=np.zeros(len(df),bool)
    # Update each horizon once, after its own confirmation bar.
    times=df.t
    ready=np.flatnonzero(due.ravel()<LIMIT)
    ready=ready[np.argsort(due.ravel()[ready],kind="stable")]
    maturity=due.ravel()[ready]
    stats=Counter()
    hashes=[]
    weight=None
    for d in range(INC,LIMIT,DAY):
        ids=np.flatnonzero((times>=d)&(times<d+DAY))
        net.eval()
        with torch.no_grad():
            for j in range(0,len(ids),2048):
                ii=ids[j:j+2048]
                out[ii]=run(ii).cpu().numpy()
        if not np.isfinite(out[ids]).all() or issued[ids].any():
            raise ValueError("Invalid issue")
        hashes.append(digest(out[ids].tobytes()))
        issued[ids]=True
        lo,hi=np.searchsorted(maturity,[d,d+DAY])
        pending=ready[lo:hi]
        if not issued[pending//len(H)].all():
            raise ValueError("Outcome before forecast")
        # Score the sealed forecasts before learning from their targets.
        truth=y.reshape(-1,5)[pending]
        forecast=out.reshape(-1,7)[pending]
        stats["abs_error"]+=float(np.abs(truth[:,1:3]-forecast[:,3:5]).sum())
        stats["mature"]+=len(pending)
        net.train()
        for start in range(0,len(pending),2048):
            part=pending[start:start+2048]
            i,k=np.divmod(part,len(H))
            z=run(i)[row[:len(i)],torch.as_tensor(k,device="cuda")]
            target=torch.as_tensor(y[i,k],device="cuda")
            ce=nn.functional.cross_entropy(z[:,:3],target[:,0].long())
            econ=nn.functional.smooth_l1_loss(z[:,3:5],target[:,1:3])
            risk=nn.functional.smooth_l1_loss(z[:,5:],target[:,3:])
            if weight is None or start==0:
                def norm(loss):
                    return float(torch.autograd.grad(loss,net.base.gru.weight_ih_l0,retain_graph=True)[0].norm())
                a,b=norm(ce),norm(econ)
                if weight is None:
                    if d>=CAL or not b>0:
                        raise ArithmeticError("Economic gradient")
                    weight=float(np.clip(a/b,1,4))
                stats["ce_grad"]+=a
                stats["net_grad"]+=weight*b
                stats["days"]+=1
            opt.zero_grad(set_to_none=True)
            (ce+weight*econ+.5*risk).backward()
            nn.utils.clip_grad_norm_(net.parameters(),1.,error_if_nonfinite=True)
            opt.step()
            stats["steps"]+=1
    if not issued.all() or stats["mature"]!=len(ready):
        raise ValueError("Incomplete timeline")
    print("economic training",stats,weight,flush=True)
    dump(OUT/"training.json",dict(stats=stats,weight=weight,forecasts=hashes,
         gpu_peak=torch.cuda.max_memory_allocated(),horizons=H,
         counts=(due<LIMIT).sum(0).tolist()))
    return out


def economic():
    s=parent()
    data=prepare(s)
    df,ctx=features(data)
    y,due=targets(data,df)
    z=train(s,data,df,y,due,ctx)
    np.savez_compressed(OUT/"multi.npz",D=z,identity=digest(data[3].tobytes()))


def calibration(df,h,pred,target,due,categories,*,audit=None,asof=None):
    """As-of daily statistics. No eligibility or score from a later day."""
    p=probabilities(pred)
    side=p.argmax(1)
    key=10*side+np.minimum(9,(p.max(1)*10).astype(int))
    choose=side==2
    observed=np.where(choose,target[:,1],target[:,2])
    expected=np.where(choose,pred[:,3],pred[:,4])
    risk=np.maximum(.01,np.where(choose,pred[:,6],pred[:,5]))
    group=key*len(set(categories))+np.asarray(categories)[df.s]
    local=(key*len(categories)+df.s)*6+df.regime
    score=np.full(len(df),-np.inf)
    lower=np.full(len(df),np.nan)
    est=lower.copy()
    category=lower.copy()
    error=lower.copy()
    status=np.zeros(len(df),np.int8)
    intraday=(df.t%DAY+h*60<=DAY-300)
    start,first,limit=(INC,CAL,LIMIT) if asof is None else (asof-30*DAY,asof,asof+DAY)
    mature=(due<limit)&intraday
    # Use maturity day, not the date of the signal, for rolling estimates.
    bins=(due//DAY-start//DAY)*30+key
    lengths=(limit-start)//DAY*30
    def totals(value):
        return np.bincount(bins[mature],weights=value[mature],minlength=lengths).reshape(-1,30)
    counts=totals(np.ones(len(df)))
    daily=totals(observed)/np.maximum(1,counts)
    truth=np.stack([totals(target[:,0]==i) for i in range(3)],axis=-1)
    ordered=np.argsort(due,kind="stable")
    for day in range(first,limit,DAY):
        d=day//DAY-start//DAY
        j=np.flatnonzero(df.day==day//DAY)
        l,r=np.searchsorted(due[ordered],[day-30*DAY,day])
        past=ordered[l:r]
        past=past[intraday[past]]
        if not len(past):
            status[j]=1
            continue
        sl=slice(d-30,d)
        dates=(counts[sl]>0).sum(0)
        mean=daily[sl].sum(0)/np.maximum(1,dates)
        var=((daily[sl]-mean)**2*(counts[sl]>0)).sum(0)/np.maximum(1,dates-1)
        low=mean-1.96*np.sqrt(var/np.maximum(1,dates))
        enough=(counts[sl].sum(0)>=100)&(dates>=10)
        stable=(daily[d-30:d-15].sum(0)>0)&(daily[d-15:d].sum(0)>0)
        vote=truth[sl].sum(0).argmax(1)
        k=key[j]
        lower[j]=low[k]
        edge=mean[k]
        for ids in (group,local):
            length=int(ids.max())+1
            n=np.bincount(ids[past],minlength=length)[ids[j]]
            value=np.bincount(ids[past],weights=observed[past],minlength=length)[ids[j]]
            edge=(value+100*edge)/(n+100)
            if ids is group:category[j]=edge
        est[j]=edge
        err=np.bincount(key[past],weights=(observed[past]-expected[past])**2,minlength=30)
        error[j]=np.sqrt(err[k]/np.maximum(1,counts[sl].sum(0)[k]))
        filters=[side[j]==1,~intraday[j],~enough[k],vote[k]!=side[j],low[k]<=0,
                             ~stable[k],edge<=0,expected[j]<=0,(side[j]-1)*df.m1[j]<0]
        if audit is not None:
            for code,flag in zip((2,3,1,4,5,6,7,8,9),filters):
                audit[j,code]=flag
        status[j]=np.select(filters,
                            [2,3,1,4,5,6,7,8,9],default=0)
        value=np.minimum(expected[j],edge)/(risk[j]+error[j])
        score[j]=np.where(status[j]==0,value/(1.+df.thin[j]+df.wide[j]),-np.inf)
    return dict(p=p,side=side,expected=expected,observed=observed,risk=risk,
                error=error,lower=lower,category=category,estimate=est,status=status,score=score)


def schedule(df,names):
    # Current weekly template is a pre-trade guard, never a future path lookup.
    weekly=sessions()
    remaining=np.zeros(len(df),int)
    clock=(df.t+4*DAY)%(7*DAY)
    for i,n in enumerate(names):
        ix=np.flatnonzero(df.s==i)
        for day,a,b in weekly[n]:
            span=b-a if b>a else DAY+b-a
            t=(clock[ix]-day*DAY-a)%(7*DAY)
            remaining[ix]=np.maximum(remaining[ix],span-t-1)
    return remaining


def event_book(df,cat,chosen,side,score):
    from collections import defaultdict
    events=defaultdict(dict)
    plans={}
    names=list(cat)
    for a in np.flatnonzero(df.t>=CAL):
        n=names[df.s[a]]
        t=int(df.t[a])
        action=int(side[a]) if chosen[a] else 0
        if action:
            plans[t,n]=(int(chosen[a]),float(score[a]))
        events[t][n]=(action,0,float(df.vol[a]),float(df.price[a]),True,
                      float(df.cost[a]*df.vol[a]),None,float(df.spread[a]*df.vol[a]),int(df.i[a]))
    return events,plans


REASONS=("pass","sample","flat","rollover","discord","lower","instability","local","net","M1","session","rank","frozen")
REGIMES=("down_low","down_high","range_low","range_high","up_low","up_high")


def diagnostic(rows,df,tag,h,pred,target,due,a,accepted):
    side=a["side"]
    sign=side-1
    truth=target[:,0].astype(int)
    ok=(due<LIMIT)
    pred_net=np.where(sign==0,0,a["expected"])
    actual=np.where(sign==0,0,a["observed"])
    brier=((a["p"]-np.eye(3)[truth])**2).sum(1)
    mae=np.abs(pred[:,3:5]-target[:,1:3]).mean(1)
    names=list(rows["names"])
    cat=rows["cat"]
    cats=np.array([ev.group(cat[n]) for n in names])
    start=np.flatnonzero(df.t>=CAL)
    def mean(ar,i):
        values=ar[i]
        values=values[np.isfinite(values)]
        return float(values.mean()) if len(values) else None

    def add(axis,key,j):
        i=j[ok[j]]
        u=i[sign[i]!=0]
        cm=np.bincount(truth[i]*3+side[i],minlength=9).reshape(3,3)
        f=cm.sum(1)>0
        # Separate the signal distribution from outcomes on complete paths.
        status=np.bincount(a["status"][j],minlength=len(REASONS))
        days=np.unique(df.day[u])
        sums=np.bincount(df.day[u]-DAY0,weights=actual[u])
        r=dict(case=tag,h=h,axis=axis,key=key,rows=len(j),mature=len(i),directional=len(u),
               days=len(days),short=int((sign[j]<0).sum()),flat=int((sign[j]==0).sum()),
               long=int((sign[j]>0).sum()),balanced=float((cm.diagonal()[f]/cm.sum(1)[f]).mean()) if f.any() else None,
               brier=mean(brier,i),mae=mean(mae,i),gross=mean(rows["gross"],u),
               spread=mean(df.spread,u),commission=mean(df.fee,u),slippage=mean(df.slip,u),
               net=mean(actual,u),pred_net=mean(pred_net,u),pred_gross=mean(rows["pg"],u),
               calibrated=mean(a["estimate"],u),uncertainty=mean(a["error"],u),
               adverse=mean(a["risk"],u),favorable=mean(rows["fav"],u),reward_risk=mean(rows["rr"],u),
               p_short=mean(a["p"][:,0],i),p_long=mean(a["p"][:,2],i),
               p_flat=mean(a["p"][:,1],i),p_cover=mean(rows["pc"],u),
               true_short=int(cm[0].sum()),true_flat=int(cm[1].sum()),true_long=int(cm[2].sum()),
               admitted=int(accepted[j].sum()),rejected=int(len(j)-accepted[j].sum()),
               days_positive=int((sums>0).sum()),before_funding_only=(h==1440))
        if axis=="symbol":
            r.update(category=ev.group(cat[key]),depth=int(rows["depth"][key]))
        r.update({"filter_"+k:int(v) for k,v in zip(REASONS,status)})
        rows["report"].append(r)
    rows.update(gross=actual+df.cost,pg=pred_net+df.cost,fav=np.where(sign>0,pred[:,5],pred[:,6]),
                rr=pred_net/a["risk"],pc=a["p"].max(1))
    add("all","all",start)
    for axis,values,labels in (("symbol",df.s,names),("direction",side,NAMES),
                                ("regime",df.regime,REGIMES),("category",cats[df.s],None)):
        for v in np.unique(values[start]):
            add(axis,labels[v] if labels else str(v),start[values[start]==v])


def evaluate():
    s=parent()
    data=prepare(s)
    df,_=features(data)
    y,due=targets(data,df)
    names=list(data[0])
    rows=dict(report=[],names=names,cat=data[0],depth={n:len(r) for n,r in data[1].items()})
    cats=[ev.group(data[0][n]) for n in names]
    categories=[sorted(set(cats)).index(c) for c in cats]
    remaining=schedule(df,names)
    archive=np.load(OUT/"controls.npz")
    controls=dict(archive)
    if len(controls["A"])!=len(df):
        # EXP-044 stores the last close at LIMIT but does not score it.
        keep=data[-2][data[-1] & (data[-2]>=INC)]<LIMIT
        for tag in "AB":
            controls[tag]=controls[tag][keep]
    multi=np.load(OUT/"multi.npz")
    if any(str(src["identity"])!=digest(data[3].tobytes()) for src in (controls,multi)):
        raise ValueError("Changed features")
    z=multi["D"]
    if not np.allclose(y[:,1],data[4][df.g,1],atol=1e-4):
        # Targets clipped at an unavailable end are never used.
        ok=due[:,1]<LIMIT
        if not np.allclose(y[ok,1],data[4][df.g[ok],1],atol=1e-4):
            raise ValueError("Label mismatch")
    for tag in "ABCD":
        best=np.full(len(df),-np.inf)
        chosen=np.zeros(len(df),int)
        side=np.zeros(len(df),int)
        result=[]
        for k in (range(len(H)) if tag=="D" else [1]):
            h=H[k]
            pred=z[:,k] if tag=="D" else controls["B" if tag=="C" else tag]
            a=calibration(df,h,pred,y[:,k],due[:,k],categories)
            if tag in "AB":
                if json.loads((OUT/f"{tag}0.json").read_bytes())["stats"]["n"]:
                    raise ValueError("Original calibration no longer empty")
                a["status"][:]=12
                a["score"][:]=-np.inf
                a["estimate"][:]=np.nan
                a["error"][:]=np.nan
            if tag=="D":
                a["status"][(a["status"]==0)&(remaining<h*60)]=10
                a["score"][remaining<h*60]=-np.inf
            take=a["score"]>best
            best[take]=a["score"][take]
            chosen[take]=h
            side[take]=a["side"][take]-1
            result.append((k,pred,a))
        for k,pred,a in result:
            selected=chosen==H[k]
            a["status"][(a["status"]==0)&~selected]=11
            diagnostic(rows,df,tag,H[k],pred,y[:,k],due[:,k],a,selected)
        print(tag,Counter(chosen[df.t>=CAL]),flush=True)
        if tag in "CD":
            events,plans=event_book(df,data[0],chosen,side,best)
            # Save the selected attribution, never raw feed data.
            selection={}
            for ix in np.flatnonzero(chosen):
                key=f"{df.t[ix]}|{names[df.s[ix]]}"
                selection[key]=[int(chosen[ix]),float(best[ix]),int(df.regime[ix]),int(side[ix])]
            dump(OUT/f"{tag}-selection.json",selection)
            simulate(tag,events,data,{},plans if tag=="D" else None)
            del events
    dump(OUT/"diagnostics.json",rows["report"])
    prospective(s,data,df,controls["A"])


def prospective(s,data,df,reference):
    live=max((read(p) for p in DIR.glob("current*.pt")),key=lambda x:x["serial"])
    if not all(np.array_equal(s[k],live[k]) for k in ("mu","std")):
        raise ValueError("Scaler changed")
    blocks={}
    for t,h in live["files"].items():
        path=DIR/f"forecast-{t}.pt"
        if digest(path.read_bytes())!=h:
            raise ValueError("Forecast integrity")
        blocks[t]=read(path)
    ids=[(t,i) for (t,i,k),o in live["ledger"].items()
         if k==1 and o["status"]=="stable" and blocks[t]["items"][i]["a"]]
    for t,i in ids:
        b=blocks[t]
        item=b["items"][i]
        o=live["ledger"][t,i,1]
        if not t<=b["issued"]<t+300 or o["observed"]<t+3660:
            raise ValueError("Forecast timing")
        if int(o["y"][0])!=1+int(o["delta"]>item["cost"])-int(o["delta"]<-item["cost"]):
            raise ValueError("Class mismatch")
    x=np.stack([blocks[t]["x"][i] for t,i in ids])
    norm=np.clip((x-s["mu"])/s["std"],-8,8).astype(np.float32)
    raw=data[3][df.g[df.t>=CAL]]
    shift=norm[:,-1].mean(0)-raw.mean(0)
    def summary(p):
        return dict(n=len(p),mean=p.mean(0).tolist(),classes=np.bincount(p.argmax(1),minlength=3).tolist(),
                    quantiles=np.quantile(p[:,0],[.1,.5,.9]).tolist())
    info=dict(serial=live["serial"],memory_before=live["baseline"],memory_now=live["metrics"][-1]["memory"],
              truth=np.bincount([int(live["ledger"][t,i,1]["y"][0]) for t,i in ids],minlength=3).tolist(),
              largest_shift={str(j):float(shift[j]) for j in np.argsort(abs(shift))[-8:]},
              clipped=[float((abs(a)>=8).mean()) for a in (raw,norm[:,-1])],
              history=summary(probabilities(reference[df.t>=CAL])))
    for name in ("fixed","adaptive"):
        prob=np.stack([blocks[t][name+"_p"][i,1] for t,i in ids])
        info[name]=summary(prob)
        info[name]["by_day"]={str(day):summary(prob[[t//DAY==day for t,i in ids]])
                              for day in sorted(set(t//DAY for t,i in ids))}
        if name=="fixed":
            with torch.no_grad():
                rebuilt=model(s).eval()(torch.from_numpy(norm).cuda()).cpu().numpy()
            info["max_diff"]=float(abs(prob-probabilities(rebuilt[:,1])).max())
    # Same sealed inputs with closed higher-timeframe context masked, diagnostic only.
    hist=df.g[(df.t>=CAL)&(df.t<CAL+7*DAY)][::5]
    original=data[3][hist[:,None]+np.arange(-11,1)]
    with torch.no_grad():
        for key,state in (("parent",s),("current",live)):
            net=model(state).eval()
            def infer(a):
                out=torch.cat([net(q) for q in torch.from_numpy(a).cuda().split(2048)])
                return summary(probabilities(out[:,1].cpu().numpy()))
            info[key+"_historical"]=infer(original)
            info[key+"_prospective"]=infer(norm)
            test=original.copy()
            for col in (26,34,42):
                test[:,:,col:col+8]=np.clip(-s["mu"][col:col+8]/s["std"][col:col+8],-8,8)
            info[key+"_without_month_week_day"]=infer(test)
    dump(OUT/"shift.json",info)
    print("shift",info,flush=True)


def sensitivity():
    """Paired input audit only. No trades, calibration changes or retraining."""
    s=parent()
    live=max((read(p) for p in DIR.glob("current*.pt")),key=lambda x:x["serial"])
    blocks={t:read(DIR/f"forecast-{t}.pt") for t in live["files"]}
    pairs=[(t,i) for (t,i,k),o in live["ledger"].items()
           if k==1 and o["status"]=="stable" and blocks[t]["items"][i]["a"]]
    x=np.stack([blocks[t]["x"][i] for t,i in pairs])
    report=dict(serial=live["serial"],n=len(x),m1=float(x[:,-1,98].mean()),
                daily=float(x[:,-1,42].mean()),hours=len(set(t//3600 for t,i in pairs)))
    reported=np.stack([blocks[t]["fixed_p"][i,1] for t,i in pairs])
    with torch.no_grad():
        for key,state in (("parent",s),("current",live)):
            net=model(state).eval()
            for end in (106,98):
                a=x.copy()
                a[:,:,end:]=0
                z=torch.from_numpy(np.clip((a-s["mu"])/s["std"],-8,8).astype(np.float32)).cuda()
                p=probabilities(net(z).cpu().numpy()[:,1])
                report[key+str(end)]=np.bincount(p.argmax(1),minlength=3).tolist()
                if key=="parent" and end==106:
                    report["changed_argmax"]=int((p.argmax(1)!=reported.argmax(1)).sum())
    dump(OUT/"sensitivity.json",report)
    print(report)


def load(name):
    return json.loads((OUT/(name+".json")).read_bytes())


def summary(book):
    s=metrics(book)
    day=Counter()
    for z in book:
        day[z["day"]]+=z["net"]
    pos=[v["net"] for v in book if v["net"]>0]
    neg=[-v["net"] for v in book if v["net"]<0]
    curve=10000+np.cumsum([0]+[v["net"] for v in sorted(book,key=lambda z:z["exit"])])
    return dict(trades=len(book),pnl=s["net"],cost_usd=s["costs"],gross_usd=s["gross"],
                pf=s["pf"],expectancy=s["avg"],dd_closed=float(max(1-curve/np.maximum.accumulate(curve))),
                win_rate=len(pos)/len(book) if book else None,
                payoff=float(np.mean(pos)/np.mean(neg)) if pos and neg else None,
                hold_minutes=s["hours"]*60/len(book) if book else None,
                active_days=len(day),positive_days=sum(x>0 for x in day.values()),
                uncertain=sum(v["uncertain"] for v in book),breaches=sum("excess" in v for v in book))


def finish():
    import csv
    from scipy.stats import binomtest
    catalog=json.loads((ROOT/"catalog.json").read_bytes())
    inventory=load("inventory")
    fills=load("fill_costs")
    records=load("diagnostics")
    all_cases={}
    books={}
    excess=[]
    hashes={}
    for path in OUT.glob("*ticks.json"):
        for key,val in json.loads(path.read_bytes()).items():
            if hashes.setdefault(key,val)!=val:
                raise ValueError("Inconsistent tick inputs")
    for tag in ("A","B","C","D","trend"):
        chosen=load(tag+"-selection") if tag in "CD" else {}
        for stress in (0,1):
            name=tag+str(stress)
            run=load(name)
            books[name]=run
            b=run["book"]
            for trade in b:
                if "excess" in trade:
                    excess.append(dict(case=name,**trade))
                if chosen:
                    h,_,reg,direction=chosen[f"{trade['entry']}|{trade['symbol']}"]
                    assert trade["side"]==direction
                    trade.update(h=h,regime=REGIMES[reg],direction=NAMES[direction+1])
            s=run["stats"]
            days=[v for v in run["daily"].values() if abs(v)>1e-8]
            p=float(binomtest(sum(v>0 for v in days),len(days),alternative="greater").pvalue) if days else 1.
            all_cases[name]=dict(summary(b),drawdown=s["dd"],concentration=s["concentration"],
                missing=s["missing"],sign_p4=min(1.,p*4),ret=s["net"]/10000,
                gross_ret=s["gross"]/10000,weekly={})
            for z in b:
                key=str((z["entry"]-CAL)//(7*DAY)+1)
                w=all_cases[name]["weekly"]
                w[key]=w.get(key,0.)+z["net"]
    for tag in "ABCD":
        ok=gate(books[tag+"0"],books[tag+"1"],books["trend0"],books["trend1"])
        ok &= all(all_cases[tag+i]["pnl"]>all_cases["A"+i]["pnl"]
                  and not all_cases[tag+i]["missing"] and not all_cases["trend"+i]["missing"] for i in "01")
        all_cases[tag+"0"]["pass"]=ok and all_cases[tag+"1"]["sign_p4"]<=.025
    all_cases["cash"]=summary([])
    dump(OUT/"comparison.json",all_cases)

    def write(name,items):
        with (OUT/name).open("w",encoding="utf-8-sig",newline="") as f:
            w=csv.DictWriter(f,fieldnames=list(dict.fromkeys(k for r in items for k in r)))
            w.writeheader()
            w.writerows(items)

    write("breaches.csv",excess)
    count=sum(r["axis"]!="all" for r in records)
    for r in records:
        if r["h"]==1440:
            # Funding is not reconstructible. This precedes sample eligibility.
            r["filter_rollover"]=r["rows"]-r["flat"]
            r["filter_flat"]=r["flat"]
            r["filter_sample"]=0
    for r in records:
        if r["days"]>=30 and r["axis"]!="all":
            p=binomtest(r["days_positive"],r["days"],alternative="greater").pvalue
            r["adjusted_p"]=min(1.,float(p)*count)
        for stress in "01":
            values=[]
            for item in books[r["case"]+stress]["book"]:
                if item["h"]!=r["h"]:
                    continue
                axis=r["axis"]
                if axis=="all" or (axis=="category" and ev.group(catalog[item["symbol"]])==r["key"]) or item.get(axis)==r["key"]:
                    values.append(item)
            r.update({("stress_" if stress=="1" else "")+k:v for k,v in summary(values).items()})
    write("diagnostics.csv",records)
    symbol=[]
    for inv in inventory:
        n=inv["symbol"]
        if inv["excluded"]:
            symbol.append(dict(symbol=n,category=inv["category"],excluded=inv["excluded"]))
            continue
        row=dict(inv)
        for stress in (0,1):
            known=[v for v in fills if v["symbol"]==n and v["stress"]==stress and not v["uncertain"]]
            for k in ("spread_usd","slip_usd","commission_usd","swap_usd"):
                row[("stress_" if stress else "")+k]=sum(v[k] for v in known) if known else None
        row.update({f"reject_{k}":v for k,v in books["D0"]["counters"][n].items()
                    if k in ("correlation","margin","risk","minimum","missing_ticks","spread")})
        rr=[r for r in records if r["axis"]=="symbol" and r["key"]==n and r["case"]=="D"]
        for k in ("net","gross","spread","commission","slippage","pred_net","balanced","brier","mae"):
            # Exclude non-financeable 24h from instrument summaries.
            sample=[r for r in rr if r["h"]!=1440 and r[k] is not None]
            den="mature" if k in ("brier","mae","balanced") else "directional"
            if sample:
                row[k]=float(np.average([r[k] for r in sample],weights=[r[den] for r in sample]))
        for r in rr:
            row["signals_"+str(r["h"])]=r["admitted"]
        row.update({k:sum(r[k] for r in rr) for k in ("short","flat","long","admitted","rejected")})
        for stress in "01":
            book=[z for z in books["D"+stress]["book"] if z["symbol"]==n]
            row.update({("stress_" if stress=="1" else "")+k:v for k,v in summary(book).items()})
        symbol.append(row)
    write("symbols.csv",sorted(symbol,key=lambda r:bool(r["excluded"])))
    for stress in "01":
        key="stress_pnl" if stress=="1" else "pnl"
        if abs(sum(r.get(key,0) for r in symbol)-all_cases["D"+stress]["pnl"])>1e-6:
            raise ArithmeticError("Attribution")
    if len(symbol)!=len(inventory) or len({r["symbol"] for r in symbol})!=len(symbol):
        raise ValueError("Inventory mismatch")
    print("ticks",len(hashes),"breaches",len(excess))
    print("traded",[(r["symbol"],r["admitted"],r["trades"],round(r["pnl"],2)) for r in symbol if r.get("admitted")])
    print("economic",all_cases["D0"],all_cases["D1"])


def execution_audit():
    """Reconcile the observed fills of D. Do not assign a fictitious fill to gaps."""
    from backtest import quote_to_usd
    cat=json.loads((ROOT/"catalog.json").read_bytes())
    original=load("D-ticks")
    m=connect()
    records=[]
    try:
        quotes=ev.Quotes(m)
        for stress in (0,1):
            for z in load("D"+str(stress))["book"]:
                n=z["symbol"]
                v=cat[n]
                t=z["entry"]
                row=dict(symbol=n,stress=stress,entry=t,uncertain=z["uncertain"],costs=z["costs"])
                records.append(row)
                if z["uncertain"]:
                    continue
                ms,bid,ask=quotes.get(n,t,int(z["exit"])+1)
                k=np.searchsorted(ms,round(z["exit"]*1000))
                if ms[k]!=round(z["exit"]*1000):
                    raise ValueError("Missing exit tick")
                p=v["trade_tick_size"]
                slip=max(1,math.ceil(round((ask[0]-bid[0])/p)/2))*p*(stress+1)
                spread=(ask[0]-bid[0]) if z["side"]==1 else (ask[k]-bid[k])
                base=v["usd_base"]
                qty=z["margin"]/v["margin_ratio"]/(1 if base else ask[0]+2*slip/(stress+1))
                fee=2*v["commission"]*qty/v["trade_contract_size"]*(stress+1)
                move=z["side"]*(bid[k]-bid[0])
                def usd(delta):
                    return quote_to_usd(delta*qty,bid[k],ask[k],base)
                sp=usd(move)-usd(move-spread)
                sl=usd(move-spread)-usd(move-spread-2*slip)
                if abs(sp+sl+fee-z["costs"])>1e-6 or abs(usd(move)-z["gross"])>1e-6:
                    raise ArithmeticError(("Fill mismatch",n))
                row.update(spread_usd=sp,slip_usd=sl,commission_usd=fee,swap_usd=0.,
                           entry_price=float(ask[0]+slip if z["side"]==1 else bid[0]-slip),
                           exit_price=float(bid[k]-slip if z["side"]==1 else ask[k]+slip))
        if any(original.get(k)!=v for k,v in quotes.hashes.items()):
            raise ValueError("Revised ticks")
    finally:
        m.shutdown()
    dump(OUT/"fill_costs.json",records)
    for stress in (0,1):
        print(stress,{k:sum(v.get(k,0) for v in records if v["stress"]==stress and not v["uncertain"])
                      for k in ("spread_usd","slip_usd","commission_usd","costs")})


if __name__=="__main__":
    controls()
    economic()
    evaluate()
    sensitivity()
    execution_audit()
    finish()
