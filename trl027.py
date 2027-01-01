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


def closed_at(a,tf):
    if TF[tf]:
        return a+60*TF[tf]
    return (a.astype("datetime64[s]").astype("datetime64[M]")+1).astype("datetime64[s]").astype("int64")


def align(r,tf,t,point,*,strict=False):
    if r is None or not len(r):
        return np.zeros((len(t),8),np.float32)
    a=r["time"]
    close=closed_at(a,tf)
    j=np.searchsorted(close,t,side="right")-1
    o,h,l,c=(r[k] for k in ("open","high","low","close"))
    width=np.maximum(h-l,point)
    value=np.stack([np.ones(len(r)),(c-o)/width,(h-np.maximum(o,c))/width,
        (np.minimum(o,c)-l)/width,width/rolling(width,12),np.log(c/lag(c,3)),
        np.log(c/lag(c,12)),(c-rolling(c,12))/rolling(width,12)],1)
    out=value[j]
    if strict:
        out[j<12]=0
        if tf=="M1":
            out[close[j]!=t]=0
    out[(j<0)|((t-close[j])>(TF[tf]*60 if TF[tf] else 32*86400))]=0
    return out.astype(np.float32)


def features(n,v,r,cross,*,sources=None,origin=START,strict=False):
    t=r["time"]+300
    p=v["trade_tick_size"]
    o,h,l,c=(r[k] for k in ("open","high","low","close"))
    vol=np.maximum(rolling(np.maximum(h-l,np.abs(c-lag(c))),12),p)
    hi=np.maximum.reduce([lag(h,k) for k in range(1,13)])
    lo=np.minimum.reduce([lag(l,k) for k in range(1,13)])
    ret=np.log(c/lag(c))
    hh=(t%86400)/86400*2*np.pi
    dow=((t//86400+3)%7)*2*np.pi/7
    spr=r["spread"].astype(float)*v.get("point",p)
    slip=np.maximum(1,np.ceil(np.round(spr/p,8)/2))*p
    conv=c if v["usd_base"] else 1
    cost=spr+2*slip+2*v["commission"]*conv/v["trade_contract_size"]
    if "charge" in v:
        cost=spr+2*slip+v["charge"]
        conv=v["conversion"]
    mu=cross[(t-origin)//300]
    var=lambda x:np.maximum(rolling(x*x,36)-rolling(x,36)**2,0)
    corr=(rolling(mu*ret,36)-rolling(mu,36)*rolling(ret,36))/np.sqrt(var(mu)*var(ret)+1e-24)
    if strict and len(t)>=36:
        # Keep low-variance correlations independent of the discarded prefix.
        def center(v):
            a=np.lib.stride_tricks.sliding_window_view(v,36)
            return a-a.mean(1,keepdims=True)
        a,b=center(mu),center(ret)
        corr[35:]=(a*b).mean(1)/np.sqrt((a*a).mean(1)*(b*b).mean(1)+1e-24)
    cont=t-lag(t,11)==11*300
    vals=[ret,ret-lag(ret),vol/c,(c-hi)/vol,(c-lo)/vol,(h>hi)&(c<hi),(l<lo)&(c>lo),
          (c-lo)/np.maximum(hi-lo,p),spr,spr/vol,slip/vol,cost/vol,np.log1p(r["tick_volume"]),
          np.log1p(r["real_volume"]),r["tick_volume"]/300,np.sin(hh),np.cos(hh),np.sin(dow),
          np.cos(dow),mu,ret-mu,corr,np.log(c/p),vol*v["trade_contract_size"]*v["volume_min"]/conv,
          np.full(len(t),v["margin_ratio"]),cont]
    parts=[np.column_stack(vals).astype(np.float32)]
    for tf in TF:
        src=r if tf=="M5" else (sources.get(tf) if sources is not None else
                                load(n,v,tf) if tf in v["bars"] else None)
        parts.append(align(src,tf,t,p,strict=strict))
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


if __name__=="__main__":
    from lab import resume
    resume()
