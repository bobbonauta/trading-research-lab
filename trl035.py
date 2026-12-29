"""TRL-036. Advance one shared GRU by mature days, never publish the learner."""
import hashlib
import time
import io
import json
from pathlib import Path
import numpy as np
from trl034 import OUT, MON, INC, Shared, prepare039, torch, nn, save, ROOT
from trl034 import fetch, source, clean, OLD, START, datetime, timezone
from trl027_audit import checked, DAY, CONTROL, update

STATE=OUT/"learner-v4.pt"
BASE=OUT/"e009c823632700e8-best.pt"


def digest(data):
    return hashlib.sha256(data).hexdigest()


def read(path):
    raw=path.read_bytes()
    if digest(raw[32:])!=raw[:32].hex():
        raise ValueError("Invalid checkpoint")
    return torch.load(io.BytesIO(raw[32:]),weights_only=False,map_location="cpu")


def mature(ts,ids,start,end):
    if start<MON or end>INC or end<start:
        raise ValueError("Reserved interval")
    t=ts[ids]+3600
    return ids[(ts[ids]>=MON)&(t>=start)&(t<end)]


def fingerprint(bounds,x,y,a,ts,ids):
    result={}
    for n,start,size in bounds:
        j=ids[(ids>=start)&(ids<start+size)]
        if not len(j): continue
        if j.min()<start+11 or np.any(np.diff(ts[j])<=0):
            raise ValueError("Invalid history "+n)
        h=hashlib.sha256()
        for i in range(0,len(j),4096):
            k=j[i:i+4096]
            for z in (ts[k],a[k],y[k],x[k[:,None]+np.arange(-11,1)]):
                h.update(z.tobytes())
        result[n]=h.hexdigest()
    return result


def verify(previous,current):
    changed=[n for n in sorted(previous.keys()|current.keys()) if previous.get(n)!=current.get(n)]
    if changed:
        raise ValueError("Revised consumed history "+str(changed))


def advance(stop=INC, *, prepared=None, reference=False):
    if stop>INC or stop<MON or stop%DAY:
        raise ValueError("Invalid cutoff")
    identity=digest(BASE.read_bytes()+b"".join(Path(f).read_bytes().replace(b"\r\n",b"\n")
        for f in (__file__,"trl034.py","trl027.py","trl027_audit.py")))
    state=read(STATE if STATE.exists() and not reference else BASE)
    if state["info"]["version"]!="e009c823632700e8" or state["info"]["epoch"]!=28:
        raise ValueError("Unexpected parent")
    log=state.setdefault("stream",dict(identity=identity,next=MON,days=[],seen={},steps=0))
    if log["identity"]!=identity:
        raise ValueError("Source or parent changed")
    if stop<=log["next"]:
        print("No unseen eligible days",log["next"])
        return
    bounds,data=prepare(stop) if prepared is None else prepared
    x,y,a,ts,order,_,_=data
    fit=order["fit"]
    inc=order["increment"]
    if len(np.unique(inc))!=len(inc) or ts[fit].max()>=MON:
        raise ValueError("Overlapping samples")
    if not len(fit) or not len(inc):
        raise ValueError("Fit coverage changed")
    fit_hash=fingerprint(bounds,x,y,a,ts,fit)
    verify(log.setdefault("fit_hash",fit_hash),fit_hash)
    for row in log["days"]:
        j=mature(ts,inc,row["day"],row["day"]+DAY)
        verify(row["hashes"],fingerprint(bounds,x,y,a,ts,j))
    # Frozen replay schedule from EXP-039, independent of future rows.
    history=fit[np.linspace(0,len(fit)-1,state["info"]["unique"]["increment"]//10,dtype=int)]
    print("verified days",len(log["days"]),flush=True)
    net=Shared(106).cuda()
    net.load_state_dict(state["net"])
    opt=torch.optim.AdamW(net.parameters(),lr=.001)
    opt.load_state_dict(state["opt"])
    def loss(ids):
        z=x[ids[:,None]+np.arange(-11,1)]
        z=np.clip((z-state["mu"])/state["std"],-8,8).astype(np.float32)
        with torch.autocast("cuda",dtype=torch.bfloat16,enabled=torch.cuda.is_bf16_supported()):
            p=net(torch.from_numpy(z).cuda()).float()
        target=torch.from_numpy(y[ids]).cuda()
        mask=torch.from_numpy(a[ids]).cuda()
        ce=nn.functional.cross_entropy(p[:,:,:3].reshape(-1,3),target[:,:,0].long().flatten(),reduction="none").reshape(-1,2)
        reg=nn.functional.smooth_l1_loss(p[:,:,3:],target[:,:,1:],reduction="none")
        return ((ce.mean(1)+.5*reg[:,:,:2].mean((1,2)))*mask).sum()/mask.sum().clamp(min=1)+.5*reg[:,:,2:].mean()
    for day in range(log["next"],stop,DAY):
        ids=mature(ts,inc,day,day+DAY)
        if not len(ids):
            raise ValueError("No mature evidence for day")
        hashes=fingerprint(bounds,x,y,a,ts,ids)
        pos=sum(r["history"] for r in log["days"])
        replay=history[pos:pos+len(ids)//10]
        if len(replay)!=len(ids)//10: raise ValueError("Replay budget")
        for n,start,size in bounds:
            j=ids[(ids>=start)&(ids<start+size)]
            if len(j):
                if ts[j[0]]<=log["seen"].get(n,0):
                    raise ValueError("Repeated symbol timestamp")
                log["seen"][n]=int(ts[j[-1]])
        with torch.no_grad():
            pre=sum(float(loss(j))*len(j) for j in (ids[i:i+2048] for i in range(0,len(ids),2048)))
        batch=np.r_[replay,ids]
        for i in range(0,len(batch),2048):
            opt.zero_grad(set_to_none=True)
            loss(batch[i:i+2048]).backward()
            nn.utils.clip_grad_norm_(net.parameters(),1.,error_if_nonfinite=True)
            opt.step()
            log["steps"]+=1
        log["days"].append(dict(day=day,hashes=hashes,new=len(ids),history=len(replay),pre=pre/len(ids) if len(ids) else None))
        log["next"]=day+DAY
        state.update(net=net.state_dict(),opt=opt.state_dict())
        if reference: continue
        buf=io.BytesIO()
        torch.save(state,buf)
        raw=buf.getvalue()
        save(STATE,hashlib.sha256(raw).digest()+raw)
    print("days",len(log["days"]),"new",sum(r["new"] for r in log["days"]),"steps",log["steps"])


    return state


def minute_history(m,n,old,stop):
    # Keep only previously unarchived June minutes, in disjoint daily blocks.
    spec=old.get(n,{}).get("bars",{}).get("M1")
    base=checked(ROOT/f"{n}-M1.npy",spec[3]) if spec else None
    parts=[]
    raw=None
    for day in range(MON,stop,DAY):
        end=day+DAY
        limit=min(end,int(base["time"][0])) if base is not None and len(base) else end
        if limit<=day: break
        path=ROOT/f"{n}-M1-{day}.npy"
        if path.exists():
            a=checked(path)
            if len(a) and (a["time"][0]<day or a["time"][-1]>=limit):
                raise ValueError("Invalid minute archive")
        else:
            if raw is None:
                for _ in range(4):
                    raw=fetch(m,n,"M1")
                    if raw is not None: break
                    time.sleep(1)
                else: raise RuntimeError("M1 unavailable "+n)
            a=raw[(raw["time"]>=day)&(raw["time"]<limit)]
            if len(a):
                buf=io.BytesIO()
                np.save(buf,a,allow_pickle=False)
                save(path,buf.getvalue())
                save(path.with_suffix(".sha256"),digest(buf.getvalue()).encode())
        if len(a): parts.append(a)
    if base is not None:
        parts.append(base[(base["time"]>=MON)&(base["time"]<stop)])
    return clean(np.concatenate(parts)) if parts else None


def prepare(stop):
    coverage=json.loads((OUT/"coverage.json").read_bytes())
    def reader(m,n,tf,old,start):
        if tf=="M5":
            start=coverage[n]["start"]
            if start>=stop: return None
            # Leave seven days of headroom on rolling pre-2024 histories.
            if start<OLD: start+=7*DAY
            for attempt in range(4):
                r=fetch(m,n,tf)
                if r is not None and len(r): break
                time.sleep(1)
            else:
                raise RuntimeError("Missing M5 "+n)
            t=r["time"]
            r=clean(r[(t>=start)&(t<stop)&((t<OLD)|(t>=START))])
            if r is not None and r["time"][0]>start and "M5" in old.get(n,{}).get("bars",{}):
                base=source(m,n,"M5",old,start)
                r=np.concatenate((base[(base["time"]>=start)&(base["time"]<r["time"][0])],r))
            if r is None or (start>=START and r["time"][0]!=start):
                raise ValueError("Changed M5 origin "+n)
            return r
        if tf=="M1": return minute_history(m,n,old,stop)
        r=source(m,n,tf,old,start)
        return None if r is None else r[r["time"]<stop]

    bounds=[]
    data=prepare039(persist=False,boundaries=bounds,reader=reader)
    return bounds,data


def run():
    import msvcrt
    with (ROOT/"update.lock").open("a+b") as lock:
        lock.seek(0)
        msvcrt.locking(lock.fileno(),msvcrt.LK_NBLCK,1)
        print("New archive bars",update(json.loads((ROOT/"catalog.json").read_bytes()),CONTROL))
        advance()
