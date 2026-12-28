"""EXP-030. Run from the canonical workspace with the project CUDA environment."""
import os
os.environ["CUBLAS_WORKSPACE_CONFIG"]=":4096:8"
os.environ["OMP_NUM_THREADS"]="3"
import io, time, random, json, hashlib, sys, signal
from datetime import datetime, timezone
from pathlib import Path
import numpy as np
import torch
from torch import nn
import psutil
from trl027_data import ROOT, dump, save, START
from trl022 import H

torch.set_num_threads(3)
torch.use_deterministic_algorithms(True)
TF = dict(MN1=0,W1=10080,D1=1440,H8=480,H4=240,H1=60,M30=30,M15=15,M5=5,M1=1)
def date(s):
    return int(datetime.fromisoformat("2026-"+s).replace(tzinfo=timezone.utc).timestamp())
SEP,MID,OCT,DEC=map(date,["09-01","09-16","10-01","12-01"])
SEQ=12
HALT=False


def pause(*_):
    global HALT
    HALT=True


def rolling(x,w):
    c=np.r_[0.,np.cumsum(x,dtype=float)]
    i=np.arange(1,len(c))
    return (c[i]-c[np.maximum(0,i-w)])/np.minimum(i,w)


def lag(x,k=1):
    return np.r_[np.repeat(x[0],k),x][:len(x)] if not k else x[np.maximum(0,np.arange(len(x))-k)]


def load(n,v,tf):
    p=ROOT/(n+"-"+tf+".npy")
    if hashlib.sha256(p.read_bytes()).hexdigest()!=v["bars"][tf][3]:
        raise ValueError("bar hash "+n+tf)
    r=np.load(p,allow_pickle=False)
    r=r[r["time"]<DEC]
    if not (np.all(r["low"]>0) and np.all(r["high"]>=np.maximum(r["open"],r["close"])) and
            np.all(r["low"]<=np.minimum(r["open"],r["close"]))):
        raise ValueError("invalid OHLC "+n)
    return r


def align(r,tf,t,point):
    if r is None or not len(r):
        return np.zeros((len(t),8),np.float32)
    a=r["time"]
    close=a+60*TF[tf] if TF[tf] else (a.astype("datetime64[s]").astype("datetime64[M]")+1).astype("datetime64[s]").astype("int64")
    j=np.searchsorted(close,t,side="right")-1
    o,h,l,c=(r[k] for k in ("open","high","low","close"))
    width=np.maximum(h-l,point)
    value=np.stack([np.ones(len(r)),(c-o)/width,(h-np.maximum(o,c))/width,
        (np.minimum(o,c)-l)/width,width/rolling(width,12),np.log(c/lag(c,3)),
        np.log(c/lag(c,12)),(c-rolling(c,12))/rolling(width,12)],1)
    out=value[j]
    out[(j<0)|((t-close[j])>(TF[tf]*60 if TF[tf] else 32*86400))]=0
    return out.astype(np.float32)


def features(n,v,r,cross):
    t=r["time"]+300
    p=v["trade_tick_size"]
    o,h,l,c=(r[k] for k in ("open","high","low","close"))
    vol=np.maximum(rolling(np.maximum(h-l,np.abs(c-lag(c))),12),p)
    hi=np.maximum.reduce([lag(h,k) for k in range(1,13)])
    lo=np.minimum.reduce([lag(l,k) for k in range(1,13)])
    ret=np.log(c/lag(c))
    hh=(t%86400)/86400*2*np.pi
    dow=((t//86400+3)%7)*2*np.pi/7
    spr=r["spread"].astype(float)*p
    slip=np.maximum(1,np.ceil(r["spread"]/2))*p
    conv=c if v["usd_base"] else 1
    cost=spr+2*slip+2*v["commission"]*conv/v["trade_contract_size"]
    mu=cross[(t-START)//300]
    var=lambda x:np.maximum(rolling(x*x,36)-rolling(x,36)**2,0)
    corr=(rolling(mu*ret,36)-rolling(mu,36)*rolling(ret,36))/np.sqrt(var(mu)*var(ret)+1e-24)
    cont=t-lag(t,11)==11*300
    vals=[ret,ret-lag(ret),vol/c,(c-hi)/vol,(c-lo)/vol,(h>hi)&(c<hi),(l<lo)&(c>lo),
          (c-lo)/np.maximum(hi-lo,p),spr,spr/vol,slip/vol,cost/vol,np.log1p(r["tick_volume"]),
          np.log1p(r["real_volume"]),r["tick_volume"]/300,np.sin(hh),np.cos(hh),np.sin(dow),
          np.cos(dow),mu,ret-mu,corr,np.log(c/p),vol*v["trade_contract_size"]*v["volume_min"]/conv,
          np.full(len(t),v["margin_ratio"]),cont]
    parts=[np.column_stack(vals).astype(np.float32)]
    for tf in TF:
        src=r if tf=="M5" else load(n,v,tf) if tf in v["bars"] else None
        parts.append(align(src,tf,t,p))
    x=np.concatenate(parts,1)
    y=np.zeros((len(t),2,5),np.float32)
    valid=cont & (t+3600<SEP) & (r["spread"]>=0)
    for k,w in enumerate((3,12)):
        nxt=np.minimum(np.arange(len(t))+w,len(t)-1)
        valid &= t[nxt]-t==w*300
        delta=c[nxt]-c
        favorable=np.maximum.reduce([h[np.minimum(np.arange(len(t))+i,len(t)-1)] for i in range(1,w+1)])-c
        adverse=c-np.minimum.reduce([l[np.minimum(np.arange(len(t))+i,len(t)-1)] for i in range(1,w+1)])
        y[:,k]=np.stack([np.where(delta>cost,2,np.where(delta< -cost,0,1)),
            (delta-cost)/vol,(-delta-cost)/vol,favorable/vol,adverse/vol],1)
    if not np.isfinite(x).all() or not np.isfinite(y).all():
        raise ValueError(n)
    return x,y,valid,vol,cost


class Shared(nn.Module):
    def __init__(self,width):
        super().__init__()
        self.gru=nn.GRU(width,32,batch_first=True)
        self.head=nn.Linear(32,14)

    def forward(self,x):
        return self.head(self.gru(x)[1][-1]).reshape(-1,2,7)


def prepare(catalog):
    bars={n:load(n,v,"M5") for n,v in catalog.items() if not v["reason"]}
    total=np.zeros((DEC-START)//300+2)
    counts=np.zeros_like(total)
    for r in bars.values():
        idx=(r["time"]+300-START)//300
        ret=np.log(r["close"]/lag(r["close"]))
        ok=r["time"]-lag(r["time"])==300
        np.add.at(total,idx[ok],ret[ok])
        np.add.at(counts,idx[ok],1)
    arrays=[]; labels=[];indices=[];dates=[];data={};offset=0
    for n,r in bars.items():
        x,y,mask,vol,cost=features(n,catalog[n],r,total/np.maximum(counts,1))
        if not mask.any():
            continue
        ii=np.flatnonzero(mask)
        indices.append(ii+offset)
        dates.append(r["time"][ii])
        arrays.append(x);labels.append(y)
        data[n]=(r,offset,vol,cost)
        offset+=len(r)
    ids=np.concatenate(indices)[np.argsort(np.concatenate(dates),kind="stable")]
    return data,np.concatenate(arrays),np.concatenate(labels),ids


def train(x,y,ids,ident):
    random.seed(27);np.random.seed(27);torch.manual_seed(27)
    if not torch.cuda.is_available():
        raise RuntimeError("CUDA missing")
    net=Shared(x.shape[1]).cuda()
    opt=torch.optim.AdamW(net.parameters(),lr=.001)
    batch=1024 if torch.cuda.mem_get_info()[0]>4*2**30 else 256
    result=dict(version=ident,parameters=sum(p.numel() for p in net.parameters()),samples=len(ids),
                gpu=torch.cuda.get_device_name(),seconds=0.,epoch=0,batch=0,batch_size=batch,step=0)
    files=[ROOT/(ident+"-"+str(i)+".pt") for i in range(2)]
    def restore():
        for path in sorted((p for p in files if p.exists()),key=lambda p:p.stat().st_mtime_ns,reverse=True):
            try:
                raw=path.read_bytes()
                if hashlib.sha256(raw).hexdigest()!=path.with_suffix(".sha256").read_text():
                    continue
                d=torch.load(io.BytesIO(raw),weights_only=False,map_location="cpu")
                if d["info"]["version"]!=ident:
                    continue
                net.load_state_dict(d["net"]);opt.load_state_dict(d["opt"])
                torch.set_rng_state(d["cpu"]);torch.cuda.set_rng_state(d["cuda"])
                np.random.set_state(d["np"]);random.setstate(d["py"])
                result.update(d["info"])
                return d["mu"],d["std"]
            except (OSError,ValueError,RuntimeError,KeyError):
                continue
    norm=restore()
    if norm is None:
        sums=np.zeros(x.shape[1]);sq=sums.copy()
        for start in range(0,len(ids),32768):
            a=x[ids[start:start+32768]].astype(float)
            sums+=a.sum(0);sq+=(a*a).sum(0)
        mu=sums/len(ids);std=np.maximum(sq/len(ids)-mu**2,1e-12)**.5
    else:
        mu,std=norm
    for start in range(0,len(x),32768):
        block=x[start:start+32768]
        block[:]=np.clip((block-mu)/std,-8,8)
    batch=result["batch_size"]
    def checkpoint():
        torch.cuda.synchronize()
        result.update(vram=torch.cuda.max_memory_allocated(),rss=psutil.Process().memory_info().rss)
        path=files[result["step"]%2]
        stream=io.BytesIO()
        torch.save(dict(info=result,net=net.state_dict(),opt=opt.state_dict(),mu=mu,std=std,
             cpu=torch.get_rng_state(),cuda=torch.cuda.get_rng_state(),np=np.random.get_state(),
             py=random.getstate()),stream)
        raw=stream.getvalue()
        save(path,raw);save(path.with_suffix(".sha256"),hashlib.sha256(raw).hexdigest().encode())
        dump(ROOT/"progress.json",result)
        print(result,flush=True)
    offsets=np.arange(1-SEQ,1)
    last=time.monotonic()
    epoch0=result["epoch"]
    for epoch in range(epoch0,2):
        for i in range(result["batch"],len(ids),batch):
            j=ids[i:i+batch]
            pred=net(torch.from_numpy(x[j[:,None]+offsets]).cuda())
            target=torch.from_numpy(y[j]).cuda()
            loss=nn.functional.cross_entropy(pred[:,:,:3].reshape(-1,3),target[:,:,0].long().flatten())
            loss+=nn.functional.smooth_l1_loss(pred[:,:,3:],target[:,:,1:])
            opt.zero_grad();loss.backward();nn.utils.clip_grad_norm_(net.parameters(),1.);opt.step()
            result.update(batch=i+len(j),step=result["step"]+1)
            if time.monotonic()-last>180 or HALT or (ROOT/"pause").exists() or result["step"]==100:
                result["seconds"]+=time.monotonic()-last;checkpoint();last=time.monotonic()
                if HALT or (ROOT/"pause").exists():
                    raise SystemExit("checkpoint paused")
        result.update(epoch=epoch+1,batch=0,seconds=result["seconds"]+time.monotonic()-last)
        checkpoint();last=time.monotonic()
    net.eval()
    probe=torch.from_numpy(x[ids[:32,None]+offsets]).cuda()
    with torch.no_grad():
        before=net(probe)
        if restore() is None or not torch.equal(before,net(probe)):
            raise RuntimeError("checkpoint mismatch")
    result["restored"]=True
    dump(ROOT/"progress.json",result)
    return net


def main():
    signal.signal(signal.SIGINT,pause)
    cat=json.loads((ROOT/"catalog.json").read_bytes())
    version=hashlib.sha256(Path(__file__).read_bytes()+json.dumps({n:v["bars"] for n,v in cat.items() if not v["reason"]},sort_keys=True).encode()).hexdigest()[:16]
    data,x,y,ids=prepare(cat)
    print("prepared",len(data),x.shape,len(ids),flush=True)
    net=train(x,y,ids,version)
    with torch.no_grad():
        for n,(r,offset,vol,cost) in data.items():
            idx=np.flatnonzero((r["time"]+300>=SEP)&(r["time"]+300<OCT)&(np.arange(len(r))>=SEQ-1))
            if not len(idx):
                continue
            pred=np.concatenate([net(torch.from_numpy(x[offset+j[:,None]+np.arange(1-SEQ,1)]).cuda()).cpu().numpy()
                                 for j in np.array_split(idx,(len(idx)+1023)//1024)])
            buf=io.BytesIO()
            np.savez(buf,idx=idx,pred=pred,y=y[offset+idx],vol=vol[idx],cost=cost[idx])
            save(ROOT/(version+"-"+n+".npz"),buf.getvalue())
    if "--fit-only" not in sys.argv:
        from trl027_eval import evaluate
        evaluate()


if __name__=="__main__":
    main()
