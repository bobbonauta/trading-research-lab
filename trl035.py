"""TRL-035. Advance one shared GRU by mature days, never publish the learner."""
import hashlib
import io
import json
from pathlib import Path
import numpy as np
from trl034 import OUT, MON, INC, Shared, prepare039, torch, nn, save, ROOT
from trl027_audit import DAY, CONTROL, update

STATE=OUT/"learner-v2.pt"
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


def advance(stop=INC, *, prepared=None):
    if stop>INC or stop<MON or stop%DAY:
        raise ValueError("Invalid cutoff")
    identity=digest(BASE.read_bytes()+b"".join(Path(f).read_bytes().replace(b"\r\n",b"\n")
        for f in (__file__,"trl034.py","trl027.py","trl027_audit.py")))
    state=read(STATE if STATE.exists() else BASE)
    if state["info"]["version"]!="e009c823632700e8" or state["info"]["epoch"]!=28:
        raise ValueError("Unexpected parent")
    log=state.setdefault("stream",dict(identity=identity,next=MON,days=[],seen={},steps=0))
    if log["identity"]!=identity:
        raise ValueError("Source or parent changed")
    if stop<=log["next"]:
        print("No unseen eligible days",log["next"])
        return
    bounds,data=prepare() if prepared is None else prepared
    x,y,a,ts,order,_,_=data
    h=hashlib.sha256()
    for k in ("fit","increment"):
        ids=order[k]
        for i in range(0,len(ids),16384):
            j=ids[i:i+16384]
            for z in (ts[j],a[j],y[j],x[j[:,None]+np.arange(-11,1)]):
                h.update(z.tobytes())
    schema=h.hexdigest()
    if log.setdefault("schema",schema)!=schema:
        raise ValueError("Revised historical inputs")
    for k in ("fit","increment"):
        if digest(order[k].tobytes())!=state["order_hash"][k]:
            raise ValueError("Revised sample order "+k)
    fit=order["fit"]
    inc=order["increment"]
    if len(np.unique(inc))!=len(inc) or ts[fit].max()>=MON:
        raise ValueError("Overlapping samples")
    history=fit[np.linspace(0,len(fit)-1,len(inc)//10,dtype=int)]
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
        pos=sum(r["history"] for r in log["days"])
        replay=history[pos:pos+len(ids)//10]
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
        log["days"].append(dict(day=day,new=len(ids),history=len(replay),pre=pre/len(ids) if len(ids) else None))
        log["next"]=day+DAY
        state.update(net=net.state_dict(),opt=opt.state_dict())
        buf=io.BytesIO()
        torch.save(state,buf)
        raw=buf.getvalue()
        save(STATE,hashlib.sha256(raw).digest()+raw)
    print("days",len(log["days"]),"new",sum(r["new"] for r in log["days"]),"steps",log["steps"])


def prepare():
    bounds=[]
    data=prepare039(persist=False,boundaries=bounds)
    return bounds,data


def run():
    import msvcrt
    with (ROOT/"update.lock").open("a+b") as lock:
        lock.seek(0)
        msvcrt.locking(lock.fileno(),msvcrt.LK_NBLCK,1)
        print("New archive bars",update(json.loads((ROOT/"catalog.json").read_bytes()),CONTROL))
        advance()
