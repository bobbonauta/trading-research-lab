"""EXP-039 shared GRU. Local evidence only."""
from trl027 import *
from trl027_data import connect, guard, reason, TERMINAL
from trl027_audit import sessions, checked
import shutil
from collections import Counter, defaultdict

OUT=ROOT/"039"
OUT.mkdir(exist_ok=True)
LIMIT=date("09-16")
OLD=1704067200
FIT,MON,INC,CAL=map(date,["05-01","06-01","07-01","08-01"])
HOURS=sessions()


def fetch(m,n,tf):
    r=m.copy_rates_from_pos(n,getattr(m,"TIMEFRAME_"+tf),0,m.terminal_info().maxbars-1)
    if r is None or not len(r):
        return None
    t=r["time"]
    return r[(t<OLD)|((t>=START)&(t<LIMIT))]


def survey():
    m=connect()
    try:
        frozen=json.loads((ROOT/"catalog.json").read_bytes())
        cat={}
        for v in m.symbols_get():
            n=v.name
            why=reason(v)
            tier="C"
            if v.path.startswith("Stock"):
                why="no verified adjustment history"
            elif v.trade_mode==4 and not v.custom and v.trade_tick_size>0 and v.trade_contract_size>0 and n in HOURS:
                tier="B"
                why=why or "no economic snapshot"
                if n in frozen and not frozen[n]["reason"]:
                    prev=frozen[n]
                    if all(getattr(v,k)==prev[k] for k in ("trade_tick_size","trade_contract_size","volume_min",
                              "volume_max","volume_step","currency_profit","trade_stops_level")):
                        tier="A"
                        why=""
            cat[n]=dict(tier=tier,why=why,group=v.path.split(chr(92))[0],point=v.trade_tick_size,
                        size=v.trade_contract_size,minimum=v.volume_min,expiry=v.expiration_time)
        if (OUT/"inventory.json").exists():
            old=json.loads((OUT/"inventory.json").read_bytes())
            for n,v in cat.items():
                if n in old and old[n].get("depth") and all(v[k]==old[n][k] for k in v):
                    v.update(depth=old[n]["depth"])
        dump(OUT/"inventory.json",cat)
        print(Counter(v["tier"] for v in cat.values()),flush=True)
        for n,v in sorted(cat.items()):
            if v["tier"]=="C" or v.get("depth"): continue
            guard(m)
            if shutil.disk_usage(ROOT).free<100*2**30: raise RuntimeError("disk")
            r=fetch(m,n,"M5")
            if r is None or len(r)<25:
                v.update(tier="C",why="no admissible M5")
            else:
                v.update(depth=[len(r),int(r["time"][0]),int(r["time"][-1])])
            print(n,v["tier"],v.get("depth"),flush=True)
            dump(OUT/"inventory.json",cat)
    finally:
        m.shutdown()


if __name__=="__main__" and "--survey" in sys.argv:
    survey()

from trl027_eval import read_inputs, calibrate, decisions, simulate, Quotes
from trl027_report import gate


def diagnose(inputs,cut,stop,validity=None,minutes=None,journal=None):
    days={}
    table=calibrate(inputs,cut,validity,days)
    dist=defaultdict(Counter)
    first=defaultdict(Counter)
    flags=defaultdict(Counter)
    latest={}
    by={a[0]:a for a in inputs}
    def trace(n,i,f,raw,d,cp):
        _,v,r,ii,t,pred,prob,side,key,y,cost,vol=by[n]
        reason=next((k for k,val in f.items() if val and k!="m1_missing"),"pass")
        assert bool(d)==(reason=="pass")
        j=ii[i]
        mature=not f["gap"] and t[i]+3600<stop and j+12<len(r) and r["time"][j+12]-r["time"][j]==3600
        for symbol in (n,"ALL"):
            a=dist[symbol]
            a["observations"]+=1
            a["valid"]+=int(not f["gap"])
            a[("short","flat","long")[raw+1]]+=1
            a["bin"+str(key[i])]+=1
            a["filtered_flat"]+=int(raw!=0 and not d)
            first[symbol][reason]+=1
            for k,val in f.items():
                flags[symbol][k]+=int(val)
            if mature and not d:
                a["mature_flat"]+=1
                a["missed" if max(y[i,1:3])>0 else "insufficient_move"]+=1
                a["avoided"]+=int(raw!=0 and y[i,1 if raw==1 else 2]<0)
        if journal is not None:
            vals=y[i,1:].tolist() if mature else [None]*4
            journal.writerow([n,int(t[i]),int(raw),int(d),reason,*prob[i],*(cp or [""]*3),
                              *pred[i,3:],*vals,vol[i],cost[i],
                              r["close"][j+12]-r["close"][j] if mature else "",
                              pred[i,3]-vals[0] if mature else "",pred[i,4]-vals[1] if mature else ""])
        latest[n]=(int(t[i]),d,reason,cp)
    events,brier=decisions(inputs,table,cut,stop,validity,minutes,trace)
    def rates(row,n):
        return {k:[int(x),round(100*x/n,5)] for k,x in row.items()}
    result={}
    for n,a in dist.items():
        total=a["observations"]
        assert sum(first[n].values())==total
        result[n]=dict(n=total,counts=rates(a,total),first=rates(first[n],total),flags=rates(flags[n],total))
    bins={str(k):[days.get(k,0),*table.get(k,[None,None,0])] for k in range(30)}
    return dict(bins=bins,trace=result,brier=brier,latest=latest),events


def original():
    from lab import ready
    if not ready(): raise RuntimeError("archive")
    version=json.loads((ROOT/"progress.json").read_bytes())["version"]
    for path in ROOT.glob(version+"-*.pt"):
        assert hashlib.sha256(path.read_bytes()).hexdigest()==path.with_suffix(".sha256").read_text()
    inputs=list(read_inputs(version,json.loads((ROOT/"catalog.json").read_bytes())))
    diag,events=diagnose(inputs,MID,OCT)
    old=json.loads((ROOT/"summary.json").read_bytes())["fixed0"]["reasons"]
    a=diag["trace"]["ALL"]
    assert a["n"]==old["available"] and a["counts"]["valid"][0]==old["analyzed"] and not a["first"].get("pass")
    dump(OUT/"before.json",diag)
    print(a,flush=True)


if __name__=="__main__" and "--original" in sys.argv:
    original()

def clean(r):
    if r is None or not len(r): return None
    good=(r["low"]>0)&(r["high"]>=np.maximum(r["open"],r["close"]))&(r["low"]<=np.minimum(r["open"],r["close"]))&np.isfinite(r["high"])&(r["spread"]>=0)
    if np.any(np.diff(r["time"])<=0): raise ValueError("unsorted")
    return r[good] if good.any() else None


def source(m,n,tf,old,start):
    p=ROOT/(n+"-"+tf+".npy")
    base=None
    if n in old and tf in old[n].get("bars",{}):
        a=checked(p,old[n]["bars"][tf][3])
        base=a[a["time"]<LIMIT]
    if base is not None and len(base) and tf!="M1" and start>=START:
        return clean(base)
    if tf=="M5" or tf=="M1":
        b=fetch(m,n,tf)
    else:
        span=TF[tf]*60 or 32*86400
        b=m.copy_rates_range(n,getattr(m,"TIMEFRAME_"+tf),
            datetime.fromtimestamp(start,timezone.utc),datetime.fromtimestamp(LIMIT-1,timezone.utc))
        if b is not None:
            b=b[(b["time"]+span<OLD)|((b["time"]>=START)&(b["time"]<LIMIT))]
    if base is not None and len(base):
        if b is None: return clean(base)
        b=np.concatenate((b[b["time"]<base["time"][0]],base))
    return clean(b)


def continuity(t,hours):
    grid=np.arange(7*288)*300
    open_now=np.zeros(len(grid),bool)
    week=7*86400
    for d,a,b in hours:
        begin=d*86400+a
        open_now|=((grid-begin)%week<(b-a if b>a else b-a+86400))|((begin-grid)%week<300)
    dt=np.diff(t)
    bad=dt!=300
    for i in np.flatnonzero((dt>300)&(dt<=73*3600)&(dt%300==0)):
        gap=np.arange(t[i]//300+1,t[i+1]//300)
        bad[i]=open_now[(gap+4*288)%len(grid)].any()
    prefix=np.r_[0,np.cumsum(bad)]
    return np.r_[np.zeros(11,bool),prefix[11:]==prefix[:-11]]


def prepare039(*, persist=True, boundaries=None, reader=source):
    cat=json.loads((OUT/"inventory.json").read_bytes())
    old=json.loads((ROOT/"catalog.json").read_bytes())
    bars={}
    m=connect()
    digest=hashlib.sha256()
    for path in ("trl027.py","trl034.py","trl027_eval.py","trl027_data.py"):
        digest.update(Path(path).read_bytes().replace(b"\r\n",b"\n"))
    try:
        for n,v in cat.items():
            if v["tier"]=="C": continue
            r=reader(m,n,"M5",old,v["depth"][1])
            if r is None or len(r)<25:
                v.update(tier="C",why="no usable M5")
                continue
            bars[n]=r
        origin=min(int(r["time"][0]) for r in bars.values())
        total=np.zeros((LIMIT-origin)//300+2)
        count=total.copy()
        for r in bars.values():
            i=(r["time"]+300-origin)//300
            valid=np.diff(r["time"],prepend=0)==300
            np.add.at(total,i[valid],np.log(r["close"]/lag(r["close"]))[valid])
            np.add.at(count,i[valid],1)
        cross=total/np.maximum(count,1)
        length=sum(map(len,bars.values()))
        x=np.empty((length,106),np.float32)
        y=np.empty((length,2,5),np.float32)
        econ=np.zeros(length,bool)
        ts=np.zeros(length,np.int64)
        masks=defaultdict(list)
        meta={}
        offset=0
        for n,r in bars.items():
            guard(m)
            row=cat[n]
            a=row["tier"]=="A"
            v=old[n] if a else dict(trade_tick_size=row["point"],trade_contract_size=row["size"],
                 volume_min=row["minimum"],commission=0,usd_base=False,margin_ratio=0)
            src={k:reader(m,n,k,old,int(r["time"][0])) for k in TF if k!="M5"}
            z,target,_,vol,cost=features(n,v,r,cross,sources=src,origin=origin)
            if not a:
                z[:,[11,23,24]]=0
                target[:,:,:3]=0
            sl=slice(offset,offset+len(r))
            if boundaries is not None: boundaries.append((n,offset,len(r)))
            t=r["time"]+300
            ok=continuity(r["time"],HOURS[n])
            z[:,25]=ok
            x[sl]=z
            y[sl]=target
            econ[sl]=a
            ts[sl]=t
            valid=ok&(np.roll(t,-12)-t==3600)
            row["samples"]={}
            for name,l,h in (("fit",0,FIT),("monitor",FIT,MON),("increment",MON,INC),
                              ("calibrate",INC,CAL),("control",CAL,LIMIT)):
                idx=np.flatnonzero(valid&(t>=l)&(t+3600<h))
                masks[name].append(offset+idx)
                row["samples"][name]=len(idx)
            row.update(start=int(t[0]-300),end=int(t[-1]),rows=len(t),valid=int(ok.sum()),
                       coverage={k:int(z[:,26+8*i].sum()) for i,k in enumerate(TF)})
            row["sha"]=hashlib.sha256(z.tobytes()+target.tobytes()+t.tobytes()).hexdigest()
            digest.update((n+row["sha"]+row["tier"]).encode())
            if not row["samples"]["fit"] and not row["samples"]["increment"]:
                row.update(tier="C",why="no mature training interval")
            if a and row["tier"]=="A":
                meta[n]=(r,offset,vol,cost,ok,src["M1"],v)
            offset+=len(r)
            if len(masks["fit"])%10==0: print("prepared",len(masks["fit"]),flush=True)
    finally:
        m.shutdown()
    if persist: dump(OUT/"coverage.json",cat)
    order={}
    for k,arrays in masks.items():
        ids=np.concatenate(arrays)
        order[k]=ids[np.argsort(ts[ids],kind="stable")]
    print("sample counts",{k:len(v) for k,v in order.items()},flush=True)
    return x,y,econ,ts,order,meta,digest.hexdigest()[:16]
