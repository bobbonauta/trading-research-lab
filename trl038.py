"""EXP-043: continuous, read-only paired forecasting on authorized development bars."""
from calendar import timegm
import io
import json
import os
import random
import signal
import time
from collections import Counter, defaultdict
from pathlib import Path

from trl037 import (FILE, STATE, PARENT, START, model, inputs, features,
                    torch, nn, np, TF, footprint, continuous, clean, read, digest)
from trl027_data import ROOT, TERMINAL, save, dump, guard
from trl027_audit import sessions
import psutil

DIR = ROOT / "043"
STOP = DIR / "stop"
BASE = "f96164367a68644de89e2877f3b2e3e3f452d6ea1b24cead2fa9bde79249a802"
H = (900, 3600)
HALT = False
END = timegm((2028, 1, 1, 0, 0, 0))
SERVER_OFFSET = 7200


def now():
    return time.time() + SERVER_OFFSET


def halt(*args):
    global HALT
    HALT = True


def packed(obj):
    stream = io.BytesIO()
    torch.save(obj, stream)
    data = stream.getvalue()
    return bytes.fromhex(digest(data)) + data


def catalog(m):
    old = json.loads((ROOT/"catalog.json").read_bytes())
    hours = sessions()
    cat, excluded = {}, Counter()
    keys = "trade_tick_size trade_contract_size volume_min volume_max volume_step currency_profit trade_stops_level".split()
    symbols = m.symbols_get()
    if not symbols or not hours:
        raise RuntimeError("Missing catalog or TRL session inventory")
    for v in symbols:
        n = v.name
        if v.path.startswith("Stock"):
            excluded["adjustments"] += 1
        elif v.trade_mode != 4 or v.custom or n not in hours or min(v.trade_tick_size,v.trade_contract_size,v.volume_min)<=0:
            excluded["contract/session"] += 1
        elif v.expiration_time and v.expiration_time <= now():
            excluded["expired"] += 1
        else:
            prev = old.get(n)
            economic = bool(prev and not prev["reason"] and all(getattr(v,k)==prev[k] for k in keys))
            cat[n] = dict(tier="A" if economic else "B", point=v.point,trade_tick_size=v.trade_tick_size,
                          trade_contract_size=v.trade_contract_size,volume_min=v.volume_min,
                          commission=prev["commission"] if economic else 0,
                          usd_base=prev["usd_base"] if economic else False,
                          margin_ratio=prev["margin_ratio"] if economic else 0)
    return cat, dict(excluded)


def synchronized(m):
    guard(m)
    ticks = [m.symbol_info_tick(n) for n in ("EURUSD","BTCUSD","XAUUSD","ETHUSD")]
    global SERVER_OFFSET
    utc=time.time()
    latest=max((t.time for t in ticks if t),default=0)
    for offset in (7200,10800):
        if abs(utc+offset-latest)<45:
            SERVER_OFFSET=offset
            return
    raise ConnectionError("Stale server clock")


def recent(m,n,tf,start,end,*,context=False):
    from trl027 import closed_at
    sec=TF[tf]*60
    if (not context and not sec) or (sec and end-start<sec):
        return None
    if not (0 if context else START)<=start<end<=END or end>now():
        raise ValueError("Window")
    # Read a rolling tail. A later tick/bar is evidence of closure only.
    size=int((now()-start)//(sec or 28*86400))+3
    r=m.copy_rates_from_pos(n,getattr(m,"TIMEFRAME_"+tf),0,min(size,99999))
    if r is None or not len(r) or m.last_error()[0]!=1:
        return None
    t=r["time"]
    return clean(r[(t>=start)&(closed_at(t,tf)<=end)])


def transition(o,stamp,fp):
    """Two distinct readings, never treating a missing quote as a revision."""
    if o["status"] in ("invalid","revoked"):
        return
    if fp is None:
        if o["status"]!="stable":
            o.update(status="missing",fp=None)
        return
    if o.get("fp")!=fp:
        if o["status"]=="stable":
            o.update(status="revoked",changed=stamp)
            return
        changed=bool(o.get("fp"))
        o.update(fp=fp,first=stamp,status="revised" if changed else "provisional")
        if changed:
            o["revisions"]=o.get("revisions",0)+1
    elif stamp-o["first"]>=60:
        o.update(status="stable",audit=stamp)


def probabilities(z):
    p=np.exp(z[...,:3]-z[...,:3].max(-1,keepdims=True))
    return p/p.sum(-1,keepdims=True)


def forecasts(m,cat,t,ref,live,parent,version):
    started=time.perf_counter()
    rows={}
    skip=Counter()
    names=list(cat)
    pivot=(t//300)%len(names) if names else 0
    for n in names[pivot:]+names[:pivot]:
        if HALT or STOP.exists() or now()-t>=220: break
        info=m.symbol_info(n)
        if info and not info.visible and not m.symbol_select(n,True):
            skip["not selectable"]+=1
            continue
        tick=m.symbol_info_tick(n)
        if not tick or tick.time<t or tick.time>=t+300:
            skip["no fresh tick"]+=1
            continue
        try:
            r=recent(m,n,"M5",max(START,t-60*300),t)
            if not continuous(r,t):
                skip["gap"]+=1
                continue
            rows[n]=r
        except ValueError:
            skip["bad bars"]+=1
    if not rows:
        return None,dict(skip)
    origin=max(START,t-60*300)
    total=np.zeros((t-origin)//300+2)
    count=total.copy()
    for r in rows.values():
        idx=(r["time"][1:]-origin)//300+1
        good=np.diff(r["time"])==300
        np.add.at(total,idx[good],np.diff(np.log(r["close"]))[good])
        np.add.at(count,idx[good],1)
    cross=total/np.maximum(count,1)
    items=[]
    minutes={}
    x=[]
    for n,r in sorted(rows.items()):
        if HALT or STOP.exists() or now()-t>=275: break
        try:
            src={k:recent(m,n,k,max(START,t-max(3600,(TF[k]*60 or 32*86400)*25)),t)
                 for k in TF if k!="M5"}
            z,_,_,vol,cost=features(n,cat[n],r,cross,sources=src,origin=origin)
            economic=cat[n]["tier"]=="A"
            if economic:minutes[n]=src["M1"]
            if not economic:
                z[:,[11,23,24]]=0
            x.append(z[-12:])
            items.append(dict(n=n,a=economic,vol=float(vol[-1]),cost=float(cost[-1]) if economic else None,
                              close=float(r["close"][-1]),prefix=footprint(r[-12:]),
                              tf=[k for i,k in enumerate(TF) if z[-1,26+8*i]]))
        except (ValueError,IndexError):
            skip["features"]+=1
    if not items:
        return None,dict(skip)
    block=dict(t=t,version=version,items=items,x=np.stack(x))
    ready=time.perf_counter()
    with torch.no_grad():
        data=inputs(block,parent)
        for k,net in (("fixed",ref),("adaptive",live)):
            z=net.eval()(data).cpu().numpy()
            if not np.isfinite(z).all(): raise ArithmeticError("Nonfinite prediction")
            block[k]=z
            block[k+"_p"]=probabilities(z)
    for i,item in enumerate(items):
        item["reason"]=["predictive only" if not item["a"] else
                        "FLAT" if p.argmax()==1 else "no approved execution"
                        for p in block["adaptive_p"][i]]
    predicted=time.perf_counter()
    from trl043 import reference_plans
    reference_plans(block,rows,minutes,cat)
    block['phases']=dict(acquire=ready-started,infer=predicted-ready,decision=time.perf_counter()-predicted,
                         fresh=len(rows),session=block.pop("scheduled"))
    return block,dict(skip)


def label(r,item):
    delta=float(r["close"][-1]-item["close"])
    cost=item["cost"] or 0
    vol=item["vol"]
    return np.array([2 if delta>cost else 0 if delta< -cost else 1,
                     (delta-cost)/vol,(-delta-cost)/vol,
                     (r["high"].max()-item["close"])/vol,
                     (item["close"]-r["low"].min())/vol],np.float32)


def diagnostics(b,i,k,y):
    item=b["items"][i]
    values={}
    for name in ("fixed","adaptive"):
        prob=b[name+"_p"][i,k]
        raw=int(prob.argmax())
        pred=b[name][i,k]
        v=dict(raw=raw,excursion=float(abs(pred[5:]-y[3:]).mean()))
        if item["a"]:
            v.update(truth=int(y[0]),wrong=raw!=int(y[0]),
                     brier=float(np.square(prob-np.eye(3)[int(y[0])]).sum()),
                     mae=float(abs(pred[3:5]-y[1:3]).mean()),
                     missed=bool(max(y[1:3])>0),avoided=bool(raw!=1 and y[1 if raw==2 else 2]<0))
        values[name]=v
    return values


def summarize(rows):
    a=[v for v in rows if "truth" in v]
    result=dict(n=len(rows),economic=len(a))
    if rows:
        result.update(excursion=float(np.mean([v["excursion"] for v in rows])),
                      distribution=np.bincount([v["raw"] for v in rows],minlength=3).tolist())
    if not a: return result
    cm=np.bincount([v["truth"]*3+v["raw"] for v in a],minlength=9).reshape(3,3)
    p=cm.diagonal()/np.maximum(cm.sum(0),1)
    r=cm.diagonal()/np.maximum(cm.sum(1),1)
    result.update(brier=float(np.mean([v["brier"] for v in a])),mae=float(np.mean([v["mae"] for v in a])),
                  balanced=float(r[cm.sum(1)>0].mean()),precision=p.tolist(),recall=r.tolist(),
                  f1=(2*p*r/np.maximum(p+r,1e-12)).tolist(),matrix=cm.tolist())
    return result


def compare(groups):
    daily={}
    for hour,rows in groups.items():
        t=min(rows)
        f,a=map(np.mean,zip(*rows[t]))
        daily.setdefault(hour//24,[]).append((f,a))
    qualified=[]
    for day,rows in sorted(daily.items()):
        if len(rows)>=8 and day<int(now()//86400):
            qualified.append((day,*map(float,np.mean(rows,axis=0))))
    return qualified

def key(t,i,k):
    return (t,i,k)


class Stream:
    def __init__(self):
        if digest(STATE.read_bytes())!=PARENT or digest(FILE.read_bytes())!=BASE:
            raise ValueError("Parent hash")
        self.parent=read(STATE)
        self.root=read(FILE)
        if self.root["parent"]!=PARENT or int(self.root["opt"]["state"][0]["step"])!=36302:
            raise ValueError("Provenance")
        self.ref=model(self.parent).eval()
        self.blocks={}
        self.last_saved=0

        self.reset()
        self.s=dict(serial=0,base=BASE,ledger={},batches=[],metrics=[],anomalies=[],files={},
                    cursors={},version=0,updates=0,stale=0,halt="",last=0,skip={},catalog={},excluded={})
        files=sorted(DIR.glob("current*.pt"),key=lambda p:p.stat().st_mtime_ns,reverse=True)
        for path in files:
            try:
                s=read(path)
            except (OSError,ValueError,RuntimeError,EOFError):
                continue
            if s["base"]!=BASE: raise ValueError("Lineage")
            self.live.load_state_dict(s["net"])
            self.opt.load_state_dict(s["opt"])
            torch.set_rng_state(s["cpu"])
            torch.cuda.set_rng_state(s["cuda"])
            random.setstate(s["py"])
            np.random.set_state(s["np"])
            self.s=s
            break
        else:
            if files: raise RuntimeError("No valid checkpoint")
        for path in sorted(DIR.glob("forecast-*.pt")):
            b=read(path)
            if b["t"] not in self.s["files"] and b["version"]!=self.s["version"]:
                raise RuntimeError("Orphan forecast version")
            self.attach(b,digest(path.read_bytes()))
        if self.s["files"].keys()!=self.blocks.keys(): raise ValueError("Missing sealed forecast")
        if self.steps()!=36302+sum(any(self.s["ledger"][j]["status"]=="stable" for j in batch)
                                  for batch in self.s["batches"]):
            raise ValueError("AdamW lineage mismatch")
        self.s["starts"]=self.s.get("starts",0)+1
        self.s["restored_steps"]=self.steps()
        self.audit_all=True

    def reset(self):
        import copy
        self.live=model(self.root)
        self.opt=torch.optim.AdamW(self.live.parameters(),lr=.001)
        self.opt.load_state_dict(copy.deepcopy(self.root["opt"]))

    def steps(self):
        return int(self.opt.state_dict()["state"][0]["step"])

    def attach(self,b,h):
        t=b["t"]
        if self.s["files"].setdefault(t,h)!=h: raise ValueError("Forecast hash")
        self.blocks[t]=b
        for i,item in enumerate(b["items"]):
            self.s["cursors"][item["n"]]=t
            for k,span in enumerate(H):
                self.s["ledger"].setdefault(key(t,i,k),dict(status="waiting" if t+span<END else "invalid"))

    def snapshot(self):
        s=self.s
        s.update(serial=s["serial"]+1,net=self.live.state_dict(),opt=self.opt.state_dict(),
                 cpu=torch.get_rng_state(),cuda=torch.cuda.get_rng_state(),py=random.getstate(),
                 np=np.random.get_state(),saved=now(),step=self.steps(),mu=self.parent["mu"],std=self.parent["std"],
                 params=dict(clip=1.,replay=.1,delay=60,horizons=H))
        save(DIR/f"current{s['serial']%2}.pt",packed(s))
        self.last_saved=time.monotonic()

    def predict(self,m,t):
        if t<=max(self.blocks,default=0) or t<START+3600 or t>=END or now()-t>=300: return
        started=time.monotonic()
        b,skip=forecasts(m,self.s["catalog"],t,self.ref,self.live,self.parent,self.s["version"])
        self.s["skip"]=skip
        if b is None: return
        synchronized(m)
        b["phases"]["cold"]=not hasattr(self,"warm049")
        self.warm049=True
        b["issued"]=now()
        self.s["acquire"]=time.monotonic()-started
        if b["issued"]>=t+300:
            self.s["skip"]={"late":len(b["items"])}
            return
        path=DIR/f"forecast-{t}.pt"
        if path.exists(): raise ValueError("Duplicate forecast")
        raw=packed(b)
        save(path,raw)
        self.attach(b,digest(raw))
        self.snapshot()

    def inspect(self,m,stamp):
        s=self.s
        pending=defaultdict(list)
        for ident,o in s["ledger"].items():
            t,i,k=ident
            end=t+H[k]
            if stamp<end+60 or o["status"] in ("invalid","revoked"): continue
            if o["status"]=="stable":
                if not self.audit_all and stamp-o["audit"]<300: continue
            elif stamp>end+7200 and o.get("attempts",0)>=2 and stamp-o["checked"]<180 and o["status"]=="missing":
                o["status"]="invalid"
                continue
            if stamp-o.get("checked",0)<60 and not self.audit_all: continue
            pending[self.blocks[t]["items"][i]["n"]].append(ident)
        self.audit_all=False
        for n,ids in pending.items():
            if HALT or STOP.exists(): break
            start=min(t for t,i,k in ids)-3600

            # Include the following (possibly open) bar solely to verify closure.
            r=m.copy_rates_from_pos(n,m.TIMEFRAME_M5,0,min(99999,int((now()-start)//300)+4))
            if r is None or m.last_error()[0]!=1: r=None
            for ident in ids:
                t,i,k=ident
                b=self.blocks[t]
                item=b["items"][i]
                o=s["ledger"][ident]
                due=t+H[k]
                fp=None
                stamp=now()
                if r is not None and len(r) and r["time"][-1]>=due:
                    left,right=np.searchsorted(r["time"],[t-3600,due])
                    a=r[left:right]
                    if np.array_equal(a["time"],np.arange(t-3600,due,300)):
                        if footprint(a[:12])!=item["prefix"]:
                            if o["status"]=="stable":
                                o.update(status="revoked",changed=stamp)
                            else:
                                o.update(status="invalid",reason="input revision")
                            continue
                        if clean(a) is not None and len(clean(a))==len(a):
                            fp=footprint(a[12:])
                o.update(checked=stamp,attempts=o.get("attempts",0)+1)
                transition(o,stamp,fp)
                if fp and o["status"]=="stable" and "y" not in o:
                    y=label(a[12:],item)
                    o.update(y=y,observed=stamp,delta=float(a["close"][-1]-item["close"]),
                             metrics=diagnostics(b,i,k,y))
        bad=[ident for ident,o in s["ledger"].items() if o["status"]=="revoked" and not o.get("logged")]
        if bad:
            for ident in bad:
                o=s["ledger"][ident]
                o["logged"]=True
                s["anomalies"].append(dict(id=ident,first=o.get("batch"),through=s["version"],at=now()))
            if any("batch" in s["ledger"][j] for j in bad):
                self.rebuild()
        return bool(pending)

    def memory(self):
        b=self.root["blocks"][0]
        ids=b["ids"][:12]
        with torch.no_grad():
            z=self.live.eval()(inputs(b,self.parent)[ids])[:,1,:3].softmax(1)
            truth=torch.as_tensor(b["y"][:12,1,0],device="cuda",dtype=torch.long)
            return float(((z-nn.functional.one_hot(truth,3))**2).sum(1).mean())

    def train(self,ids,seq):
        s=self.s
        if not ids: return
        x=[];y=[];mask=[];h=[]
        for t,i,k in ids:
            b=self.blocks[t]
            x.append(b["x"][i])
            y.append(s["ledger"][t,i,k]["y"])
            mask.append(b["items"][i]["a"])
            h.append(k)
        memory=self.root["blocks"][0]
        for j in range(len(ids)//10):
            pos=12+(seq+j)%(len(memory["ids"])-12)
            x.append(memory["x"][memory["ids"][pos]])
            y.append(memory["y"][pos,j%2])
            mask.append(True)
            h.append(j%2)
        data=inputs({"x":np.stack(x)},self.parent)
        target=torch.as_tensor(np.stack(y),device="cuda")
        valid=torch.tensor(mask,device="cuda")
        net=self.live.train()
        z=net(data)[torch.arange(len(x),device="cuda"),torch.tensor(h,device="cuda")]
        ce=nn.functional.cross_entropy(z[:,:3],target[:,0].long(),reduction="none")
        reg=nn.functional.smooth_l1_loss(z[:,3:],target[:,1:],reduction="none")
        loss=((ce+.5*reg[:,:2].mean(1))*valid).sum()/valid.sum().clamp(min=1)+.5*reg[:,2:].mean()
        if not torch.isfinite(loss): raise ArithmeticError("Nonfinite loss")
        self.opt.zero_grad(set_to_none=True)
        loss.backward()
        grad=nn.utils.clip_grad_norm_(net.parameters(),1.,error_if_nonfinite=True)
        self.opt.step()
        if not all(torch.isfinite(v).all() for v in net.parameters()):
            raise ArithmeticError("Nonfinite weights")
        s["updates"]+=1
        s["version"]+=1
        score=self.memory()
        s["stale"]=s["stale"]+1 if score>s["baseline"]*1.25 else 0
        if s["stale"]>=10: s["halt"]="memory deterioration"
        s["last"]=now()
        s["metrics"].append(dict(at=s["last"],version=s["version"],n=len(ids),history=len(x)-len(ids),
                                 step=self.steps(),loss=float(loss.detach()),grad=float(grad),memory=score))

    def rebuild(self):
        self.reset()
        s=self.s
        s["stale"]=0
        s["version"]+=1
        for seq,batch in enumerate(s["batches"]):
            valid=[j for j in batch if s["ledger"][j]["status"]=="stable"]
            self.train(valid,seq)
        self.snapshot()

    def learn(self):
        s=self.s
        if s["halt"]: return
        ids=[j for j,o in s["ledger"].items() if o["status"]=="stable" and "batch" not in o]
        if not ids or HALT or STOP.exists(): return
        if "baseline" not in s: s["baseline"]=self.memory()
        seq=len(s["batches"])
        self.train(ids,seq)
        for j in ids: s["ledger"][j]["batch"]=self.s["version"]
        s["batches"].append(ids)
        self.snapshot()

    def report(self):
        groups=defaultdict(list)
        hours=defaultdict(lambda:defaultdict(list))
        statuses=Counter()
        learned=0
        revisions=0
        for (t,i,k),o in self.s["ledger"].items():
            statuses[o["status"]]+=1
            revisions+=o.get("revisions",0)+int(o["status"]=="revoked")
            if o["status"]!="stable": continue
            learned+=int("batch" in o)
            item=self.blocks[t]["items"][i]
            for model_name,v in o["metrics"].items():
                for group in ["all",item["n"],"day"+str(t//86400),*item["tf"]]:
                    groups[f"{group}/{H[k]//60}/{model_name}"].append(v)
            if k and item["a"]:
                hours[t//3600][t].append(tuple(o["metrics"][m]["brier"] for m in ("fixed","adaptive")))
        daily=compare(hours)
        if len(daily)>=3 and daily[-1][0]-daily[-3][0]==2 and all(a>=f*1.05 for _,f,a in daily[-3:]):
            self.s["halt"]="Brier deterioration"
        return dict(status=dict(statuses),learned=learned,revisions=revisions,daily=daily,
                    scores={k:summarize(v) for k,v in groups.items()})

    def display(self,mode):
        s=self.s
        token=(len(s["ledger"]),s["updates"],len(s["anomalies"]),int(now()//86400),
               tuple(Counter(o["status"] for o in s["ledger"].values()).items()))
        if getattr(self,"_token",None)!=token:
            self._report=self.report()
            self._token=token
        report=self._report
        status=report["status"]
        total=sum(status.values())
        pending=sum(status.get(k,0) for k in ("waiting","missing","provisional","revised"))
        b=self.blocks[max(self.blocks)] if self.blocks else None
        cat=Counter(v["tier"] for v in s["catalog"].values())
        lines=[f"{mode} | {torch.cuda.get_device_name()} | v{s['version']}",
               f"Catalogo {sum(cat.values())+sum(s['excluded'].values())} A {cat['A']} B {cat['B']} | analizzati {len(b['items']) if b else 0}",
               f"Previsioni {total} pendenti {pending} consolidate {status.get('stable',0)} apprese {report['learned']}",
               f"Revisioni {report['revisions']} | AdamW {self.steps()} aggiornamenti {s['updates']}",
               "Ultimo update "+(stamp(s['last']) if s['last'] else 'nessuno')]
        for minutes in (15,60):
            a,c=[report["scores"].get(f"all/{minutes}/{name}",{}) for name in ("fixed","adaptive")]
            if a.get("economic"):
                change=100*(1-c["brier"]/a["brier"]) if a["brier"] else None
                lines.append(f"{minutes}m Brier {a['brier']:.4f}/{c['brier']:.4f} MAE {a['mae']:.3f}/{c['mae']:.3f} "+
                             (f"delta Brier {change:+.2f}%" if change is not None else "n/d"))
            else: lines.append(f"{minutes}m Brier/MAE n/d")
        lines.extend([f"Checkpoint {s['serial']} {stamp(s.get('saved',0))} | {s['halt'] or 'OK'}",
                      f"Esclusi {s['excluded']} M5 {s['skip']}"])
        report.update(lines=lines,pid=os.getpid(),at=now(),starts=s["starts"],steps=self.steps(),
                      restored=s["restored_steps"],vram=torch.cuda.max_memory_allocated(),
                      ram=psutil.Process().memory_info().rss,latest=b["t"] if b else None)
        if getattr(self,"_published",None)!=(token,mode,s["serial"]):
            dump(DIR/"status.json",report)
            self._published=(token,mode,s["serial"])
        dest=TERMINAL/"MQL5/Files"
        save(dest/"TRL038.txt",("\r\n".join(lines)+"\r\n"+str(int(time.time()))).encode("ascii","replace"))
        if b and getattr(self,"shown",0)!=b["t"]:
            for i,item in enumerate(b["items"]):
                n=item["n"]
                if not n.replace("_","").replace("-","").isalnum(): continue
                short,flat,long=b["adaptive_p"][i,1]
                line=f"{stamp(b['t'])} v{b['version']} 60m LONG {long:.3f} SHORT {short:.3f} FLAT {flat:.3f} | {item['reason'][1]}"
                save(dest/f"TRL038_{n}.txt",line.encode("ascii","replace"))
            self.shown=b["t"]
        print(stamp(now()),*lines[:4],flush=True)

    def loop(self):
        import MetaTrader5 as m
        s=self.s
        self.snapshot()
        self.display("Sincronizzazione MT5")
        connected=False
        refresh=0
        try:
            while not HALT and not STOP.exists():
                stamp_now=now()
                try:
                    if stamp_now>=END:
                        mode="RISERVA 2028 - attesa"
                    else:
                        if not connected:
                            path=TERMINAL/"terminal64.exe"
                            if not any(p.info["exe"] and Path(p.info["exe"])==path
                                       for p in psutil.process_iter(["exe"])):
                                raise ConnectionError("Aprire MT5-TRL")
                            if not m.initialize(str(path),portable=True,timeout=15000):
                                raise ConnectionError("MT5 offline")
                            connected=True
                        synchronized(m)
                        stamp_now=now()
                        if stamp_now>=END:
                            continue
                        if stamp_now>=refresh:
                            s["catalog"],s["excluded"]=catalog(m)
                            refresh=stamp_now+3600
                        t=int(stamp_now//300)*300
                        if stamp_now-t>=12:
                            self.predict(m,t)
                        synchronized(m)
                        started=time.monotonic()
                        pending=self.inspect(m,now())
                        s["inspect"]=time.monotonic()-started
                        if pending:
                            synchronized(m)
                            self.learn()
                            self.snapshot()
                        mode="MT5 online"
                except (ConnectionError,RuntimeError) as exc:
                    if isinstance(exc,RuntimeError) and str(exc) not in ("TRL demo required","Missing catalog or TRL session inventory"):
                        raise
                    mode=str(exc)
                    m.shutdown()
                    connected=False
                if time.monotonic()-self.last_saved>210:
                    self.snapshot()
                self.display(mode)
                for _ in range(20):
                    if HALT or STOP.exists(): break
                    time.sleep(1)
            self.snapshot()
            self.display("FERMO")
        finally:
            m.shutdown()


def stamp(t):
    return time.strftime("%d/%m %H:%M:%S",time.gmtime(t))


def run():
    import msvcrt
    DIR.mkdir(exist_ok=True)
    with (ROOT/"update.lock").open("a+b") as lock:
        lock.seek(0)
        msvcrt.locking(lock.fileno(),msvcrt.LK_NBLCK,1)
        if STOP.exists(): STOP.unlink()
        for sig in (signal.SIGINT,signal.SIGTERM,signal.SIGBREAK):
            signal.signal(sig,halt)
        Stream().loop()


def stop():
    DIR.mkdir(exist_ok=True)
    STOP.touch()
