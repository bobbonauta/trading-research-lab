"""EXP-047. Shared MT5 lab, paired observation only."""
import json
import os
import time
import random
from collections import Counter, defaultdict
from pathlib import Path
import numpy as np
import trl038 as a
import trl040 as prev
import trl041 as b
from trl038 import torch, nn, read, packed, save, digest, dump, ROOT, DIR, now, stamp
from trl040 import H
from trl041 import DAY, INC, CAL, LIMIT, FIT, MON, NAMES, CAT

OUT=ROOT/"047"
BASE=b.OUT/"candidate.pt"
STOP=OUT/"stop"


def load(p):
    return json.loads(p.read_bytes())


def memory_bank(data,df,ctx,y,due):
    rng=np.random.default_rng(47)
    bank={}
    for key,start,end in (("recall",b.START,FIT),("audit",FIT,MON)):
        pairs=[]
        for k in range(len(H)):
            ix=np.flatnonzero((df.t>=start)&(due[:,k]<end))
            # One random member per symbol, fortnight, regime and class.
            group=(((df.s[ix]*12+(df.t[ix]-start)//(14*DAY))*6+df.regime[ix])*3+y[ix,k,0]).astype(int)
            order=rng.permutation(len(ix))
            ids=ix[order[np.unique(group[order],return_index=True)[1]]]
            pairs.extend((i,k) for i in ids)
        rng.shuffle(pairs)
        i,k=np.array(pairs[:8192]).T
        g=df.g[i,None]+np.arange(-11,1)
        bank[key]=(data[3][g],ctx[g],k.copy(),y[i,k])
        print(key,len(i),len(set(df.s[i])),Counter(k.tolist()),flush=True)
    save(OUT/"memory.pt",packed(bank))


def historical():
    _,scale=b.restore()
    data,df,ctx,_=b.prepare(scaler=scale,diagnose=False)
    y,due=prev.targets(data,df)
    memory_bank(data,df,ctx,y,due)
    valid=df.t>=INC
    df,y,due=df[valid],y[valid],due[valid]
    cats=[prev.ev.group(data[0][n]) for n in NAMES]
    groups=[sorted(set(cats)).index(c) for c in cats]
    left=prev.schedule(df,NAMES)
    from trl035 import digest
    with np.load(b.OUT/"forecast.npz") as f:
        if str(f["identity"])!=digest(data[3].tobytes()): raise ValueError("features")
        corrected=f["corrected"]
    for tag,z in (("045",np.load(ROOT/"045/multi.npz")["D"]),("046",corrected)):
        if tag=="045":
            for j,n in enumerate(NAMES):
                ix=np.flatnonzero(df.s==j)
                df.m1[ix[~np.isin(df.t[ix]-60,b.archive(n,"M1")["time"])]]=0
        else:
            df=prev.features(data)[0]
        score=np.full(len(df),-np.inf)
        chosen=np.zeros(len(df),int)
        side=chosen.copy()
        diagnostics={}
        masks=[]
        for k,h in enumerate(H):
            flags=np.zeros((len(df),10),bool)
            c=prev.calibration(df,h,z[:,k],y[:,k],due[:,k],groups,audit=flags)
            s=c["status"]
            s[(s==0)&(left<h*60)]=10
            c["score"][left<h*60]=-np.inf
            take=c["score"]>score
            ties=(c["score"]==score)&np.isfinite(score)
            score[take]=c["score"][take]
            chosen[take]=h
            side[take]=c["side"][take]-1
            r=diagnostics[h]={}
            valid=due[:,k]<LIMIT
            err=z[:,k,3:5]-y[:,k,1:3]
            mae=np.abs(err).mean(1)
            def describe(ix):
                if not ix.any():return None
                v=mae[ix]
                return dict(n=len(v),mae=float(v.mean()),bias=err[ix].mean(0).tolist(),
                            quantiles=np.percentile(v,[50,90,95,99,100]).tolist(),
                            tail_share=float(v[v>=np.percentile(v,99)].sum()/v.sum()),
                            brier=float(((c["p"][ix]-np.eye(3)[y[ix,k,0].astype(int)])**2).sum(1).mean()))
            control=df.t>=CAL
            r["July"]=describe(valid&~control)
            r["control"]=describe(valid&control)
            r["symbol"]={n:describe(valid&control&(df.s==j)) for j,n in enumerate(NAMES)}
            r["group"]={cat:describe(valid&control&np.isin(df.s,np.flatnonzero(np.array(cats)==cat))) for cat in set(cats)}
            for d,label in ((0,"short"),(2,"long")):
                ix=control&(c["side"]==d)
                r[label]=dict(raw=int(ix.sum()),first=dict(Counter(prev.REASONS[i] for i in s[ix])),
                      concurrent={prev.REASONS[j]:int(flags[ix,j].sum()) for j in range(1,10)},
                      session=int((left[ix]<h*60).sum()),ties=int(ties[ix].sum()),
                      risk=float(c["risk"][ix].mean()),cost=float(df.cost[ix].mean()),
                      uncertainty=float(np.nanmean(c["error"][ix])) if np.isfinite(c["error"][ix]).any() else None)
            masks.append((s,c["side"]))
        events,plans=prev.event_book(df,data[0],chosen,side,score)
        original=load(ROOT/("045/D-selection.json" if tag=="045" else "046/B-plans.json"))
        if {f"{t}|{n}":v[0] for (t,n),v in plans.items()}!={k:v[0] for k,v in original.items()}:
            raise ValueError("selection")
        m=b.connect()
        try:
            prev.ev.OCT=LIMIT
            for stress in (0,1):
                trace={}
                run=prev.ev.simulate(events,data[0],data[1],prev.ev.Quotes(m),False,bool(stress),False,plans=plans,trace=trace)
                ref=load(ROOT/(f"045/D{stress}.json" if tag=="045" else f"046/B{stress}.json"))
                if run["book"]!=ref["book"]:raise ValueError("book mismatch")
                print(tag,stress,len(plans),run["stats"]["net"],flush=True)
                if stress:continue
                for h,(s,pred) in zip(H,masks):
                    for d,label in ((0,"short"),(2,"long")):
                        r=diagnostics[h][label]
                        ix=(df.t>=CAL)&(pred==d)&(s==0)
                        r["rank"]=int((ix&(chosen!=h)).sum())
                        ids=np.flatnonzero(ix&(chosen==h))
                        r["engine"]=dict(Counter(trace[df.t[i],NAMES[df.s[i]]] for i in ids))
                        assert sum(r["first"].values())==r["raw"] and r["first"].get("pass",0)==len(ids)+r["rank"]
        finally:m.shutdown()
        dump(OUT/f"filters{tag}.json",diagnostics)
        del events


def accounting():
    m=b.connect()
    rows={}
    try:
        quotes=b.exchange_quotes()(m)
        print("maxbars",m.terminal_info().maxbars)
        for n in b.additional():
            v=m.symbol_info(n)
            fx=load(b.OUT/f"{n}-fx.json")
            if not all(getattr(v,k)==CAT[n][k] for k in ("currency_margin","currency_profit","trade_tick_size","trade_contract_size","volume_min","volume_step")):
                raise ValueError(n)
            row=rows[n]=dict(checked=False,fee=3.5 if v.path.startswith("Forex") or "Metals" in v.path else 0)
            with np.load(b.OUT/f"{n}-fx.npz") as f:r=f["M5"]
            for t in r["time"][(r["time"]>=CAL)&(r["time"]%DAY==(18 if n=="CA60" else 13)*3600)][:5]:
                try:
                    raw=quotes.get(n,int(t),int(t)+60)
                    if raw is None:continue
                    ms,bid,ask=raw
                    at=ms[0]/1000
                    unit=v.volume_min*v.trade_contract_size
                    def conv(amount):
                        return quotes.convert(fx["profit_route"],amount,at)
                    tick=unit*v.trade_tick_size
                    margin=-quotes.convert(fx["margin_route"],-unit*(ask[0] if fx["mode"]==2 else 1.),at)*fx["ratio"]
                    plus,minus=conv(tick),conv(-tick)
                    if not (minus<0<plus<=-minus+1e-10 and margin>0 and ask[0]>=bid[0]>0):raise ArithmeticError(n)
                    row.update(checked=True,at=float(at),plus=plus,minus=minus,margin=margin,
                               spread=conv(unit*(bid[0]-ask[0])),quantity=v.volume_min)
                    break
                except LookupError:continue
        # A triangular accounting identity on contemporaneous real quotes.
        t=next(r["at"] for r in rows.values() if r["checked"])
        path=[("EURGBP",True),("GBPUSD",True)]
        result=[quotes.convert(path,v,t) for v in (1.,-1.)]
        assert 0<result[0]<=-result[1]
        dump(OUT/"accounting.json",dict(rows=rows,triangle=result,hashes=quotes.hashes))
        print("verified",sum(r["checked"] for r in rows.values()),result)
        gaps={}
        for n in NAMES:
            info=load(b.OUT/f"{n}-minutes.json")
            missing=[w for w in info["windows"] if w[0]<FIT and not w[4]]
            if not missing:continue
            t,end=missing[-1][:2]
            tick=m.copy_ticks_range(n,t,end-1,m.COPY_TICKS_ALL)
            gaps[n]=[t,end,0 if tick is None else len(tick)]
        dump(OUT/"depth.json",gaps)
        print("empty windows rechecked",len(gaps),sum(x[2] for x in gaps.values()))
    finally:m.shutdown()


def latest(folder):
    for p in sorted(folder.glob("current*.pt"),key=lambda p:p.stat().st_mtime_ns,reverse=True):
        try:return read(p)
        except (ValueError,OSError,EOFError,RuntimeError):continue
    raise ValueError("No intact checkpoint")


def infer(net,x,c):
    with torch.no_grad():
        return net.eval()(torch.from_numpy(x).cuda(),torch.from_numpy(c).cuda()).cpu().numpy()


class Candidate:
    def __init__(self):
        self.base=digest(BASE.read_bytes())
        self.fixed,self.scale=b.restore()
        self.net,_=b.restore()
        self.opt=torch.optim.AdamW(self.net.parameters(),lr=.001)
        self.bank=read(OUT/"memory.pt")
        self.old=read(b.OUT/"observation.pt")
        self.anchor=read(OUT/"initialA.pt")
        self.ref=a.model(self.anchor).eval()
        import trl043
        self.compact={}
        self.acache={}
        self.reads=0
        self.hours=trl043.sessions()
        self.cache={}
        self.names=NAMES+[n for n,r in load(OUT/"accounting.json")["rows"].items() if r["checked"]]
        self.s=dict(serial=0,base=self.base,ledger={},files={},batches=[],version=0,updates=0,
                    last=0,halt="",history=[],changes=[],starts=0,schema=b.schema(),cursor=0)
        if any(OUT.glob("current*.pt")):
            self.s=latest(OUT)
            s=self.s
            if s["base"]!=self.base or s["schema"]!=b.schema():raise ValueError("Lineage")
            self.restore(s)
            torch.set_rng_state(s["cpu"])
            torch.cuda.set_rng_state(s["cuda"])
            np.random.set_state(s["np"])
            random.setstate(s["py"])
            if self.steps()!=s["step"]:raise ValueError("AdamW restore")
        else:
            self.restore(read(BASE))
            if self.steps()!=21925:raise ValueError("Parent")
            self.s["memory"]=self.s["baseline"]=self.memory()
        seals=[digest(p.read_bytes()) for p in (OUT/"memory.pt",OUT/"initialA.pt")]
        if self.s.setdefault("references",seals)!=seals:raise ValueError("Reference changed")
        self.s.setdefault("sim048",dict(start=now(),A={},B={},days={}))
        self.s["starts"]+=1
        self.s["restored"]=self.steps()
        for p in sorted(OUT.glob("forecast-*.pt")):
            t=int(p.stem.split("-")[1])
            if t not in self.s["files"]:
                if read(p)["version"]!=self.s["version"]:raise ValueError("Orphan")
                self.attach(t,p)
        trl043.sealed_history(self)
        self.warm049=False
        print("restored",self.s["serial"],self.steps(),self.s["memory"],flush=True)

    def steps(self):
        return int(next(iter(self.opt.state.values()))["step"])

    def restore(self,state):
        self.net.load_state_dict(state["net"])
        self.opt.load_state_dict(state["opt"])

    def memory(self):
        x,c,k,y=self.bank["audit"]
        z=infer(self.net,x,c)[np.arange(len(k)),k]
        m=b.metrics(z,y)
        return [m["brier"],m["mae"]]

    def snapshot(self):
        s=self.s
        s.update(serial=s["serial"]+1,net=self.net.state_dict(),opt=self.opt.state_dict(),
                 step=self.steps(),saved=now(),mu=self.scale[0],std=self.scale[1],
                 cpu=torch.get_rng_state(),cuda=torch.cuda.get_rng_state(),np=np.random.get_state(),py=random.getstate())
        save(OUT/f"current{s['serial']%2}.pt",packed(s))

    def block(self,t):
        if t not in self.cache:
            p=OUT/f"forecast-{t}.pt"
            if digest(p.read_bytes())!=self.s["files"][t]:raise ValueError("Seal")
            if len(self.cache)>=900:self.cache.pop(next(iter(self.cache)))
            self.reads+=1
            self.cache[t]=read(p)
        return self.cache[t]

    def attach(self,t,p):
        s=self.s
        s["files"][t]=digest(p.read_bytes())
        block=self.block(t)
        if not t<=block["issued"]<t+300:raise ValueError("Late")
        for n in block["items"]:
            for k,h in enumerate(H):
                s["ledger"].setdefault((t,n,k),dict(status="waiting" if t+60*h<a.END else "invalid"))
        s["cursor"]=max(t,s["cursor"])

    def issue(self,m,t):
        start049=time.perf_counter()
        legacy=[u for u in self.old["seals"] if u not in self.s["files"]]
        start=self.old["start"] if legacy else t
        allowed=[]
        excluded={}
        for n in self.names:
            v=m.symbol_info(n)
            if not v or not all(getattr(v,k)==CAT[n][k] for k in (
                "trade_tick_size","trade_contract_size","volume_min","volume_step","currency_profit","currency_margin")):
                excluded[n]="contract"
                continue
            if v.point!=v.trade_tick_size:
                excluded[n]="unit mismatch"
                continue
            tick=m.symbol_info_tick(n)
            if not legacy and (not tick or tick.time<t) and n not in NAMES:
                excluded[n]="no fresh tick"
                continue
            allowed.append(n)
        if not allowed:
            self.s["excluded"]=excluded
            return
        feed=b.live_feed(start,t,names=allowed,terminal=m)
        for n in allowed.copy():
            if n not in NAMES:
                fx=load(b.OUT/f"{n}-fx.json")
                if any("M5" not in feed[2].get(pair,{}) for pair,_ in fx["profit_route"]+fx["margin_route"]):
                    excluded[n]="conversion"
                    allowed.remove(n)
        if not any(len(feed[2][n].get("M5",()))>=12 for n in allowed):
            self.s["excluded"]=excluded
            return
        data,df,ctx,_=b.prepare(allowed,live=feed,scaler=self.scale,diagnose=False)
        names=list(data[0])
        for u in legacy+[t]:
            path=OUT/f"forecast-{u}.pt"
            if path.exists():continue
            old=None
            if u in legacy:
                src=b.OUT/f"obs-{u}.pt"
                if digest(src.read_bytes())!=self.old["seals"][u]:raise ValueError("Legacy fingerprint")
                old=read(src)
                if old["model"]!=self.base or not u<=old["issued"]<u+300:raise ValueError("Legacy timing")
            ix={names[df.s[j]]:j for j in np.flatnonzero(df.t==u)}
            selected=[]
            for n in old["items"] if old else self.names:
                if n not in ix:
                    excluded.setdefault(n,"DATA_INSUFFICIENT")
                    continue
                if not old:
                    tick=m.symbol_info_tick(n)
                    if not tick or not u<=tick.time<u+300:
                        excluded[n]="stale"
                        continue
                selected.append(n)
            if not selected:
                self.s["excluded"]=excluded
                continue
            ids=np.array([ix[n] for n in selected])
            g=df.g[ids,None]+np.arange(-11,1)
            x,c=data[3][g],ctx[g]
            acquired=time.perf_counter()
            frozen=infer(self.fixed,x,c)
            z=infer(self.net,x,c)
            predicted=time.perf_counter()
            items={}
            for i,n in enumerate(selected):
                j=ids[i]
                r=data[1][n]
                end=df.i[j]+1
                item=dict(i=i,vol=float(df.vol[j]),cost=float(df.cost[j]*df.vol[j]),close=float(df.price[j]),
                          prefix=a.footprint(r[end-12:end]),closes=r["close"][end-12:end].copy(),
                          spread=float(df.spread[j]*df.vol[j]),
                          context=(int(df.regime[j]),bool(df.thin[j]),bool(df.wide[j]),int(df.m1[j])))
                if old:
                    q=old["items"][n]
                    fp=digest(x[i].tobytes()+c[i].tobytes()+np.array([df.price[j],df.vol[j],df.cost[j]]).tobytes())
                    item["changed"]=q["fp"]!=fp or not np.allclose(q["z"],frozen[i],rtol=1e-5,atol=1e-5)
                    z[i]=frozen[i]=q["z"]
                items[n]=item
            if not np.isfinite(z).all():raise ArithmeticError("forecast")
            at=old["issued"] if old else now()
            if at>=u+300:continue
            block=dict(items=items,issued=at,x=x,c=c,z=z,frozen=frozen,
                       version=0 if old else self.s["version"],base=self.base)
            if not old:
                from trl043 import decisions,session_count
                block["phases"]=dict(cold=not self.warm049,acquire=acquired-start049,infer=predicted-acquired,
                                     fresh=len(items),session=session_count(t,self.names))
                self.warm049=True
                decisions(self.s,block,t,self.names)
                block["issued"]=block["decision"]
                if block["issued"]>=t+300:continue
            save(path,packed(block))
            self.attach(u,path)
            if not old:self.s["excluded"]=excluded
            for n in old["items"] if old else []:
                for k in range(7):
                    if n not in items:self.s["ledger"][u,n,k]=dict(status="unverifiable")
                    elif items[n]["changed"]:self.s["ledger"][u,n,k]["status"]="invalid"
            self.snapshot()

    def inspect(self,m,t):
        s=self.s
        groups=defaultdict(list)
        for key,o in s["ledger"].items():
            u,n,k=key
            if o["status"] in ("invalid","revoked"):continue
            if o["status"]=="unverifiable" and "cause" in o and (t-u>3*DAY or now()-o.get("checked",0)<900):continue
            if u+60*H[k]+300>t:continue
            if o["status"]=="stable" and (t-u>3*DAY or now()-o["audit"]<300):continue
            groups[n].append(key)
        rebuild=False
        for n,ids in groups.items():
            first=min(i[0] for i in ids)-3600
            r=m.copy_rates_range(n,m.TIMEFRAME_M5,first,t-1)
            if r is None:
                for key in ids:s["ledger"][key]["cause"]="MT5 unavailable"
                continue
            for key in ids:
                u,_,k=key
                o=s["ledger"][key]
                item=self.block(u)["items"][n]
                j=np.searchsorted(r["time"],u)
                end=u+H[k]*60
                from trl043 import window
                span,cause=window(r,j,u,end,self.hours.get(n))
                o.update(cause=cause,checked=now())
                if span is None:
                    if o["status"]!="stable":
                        a.transition(o,now(),None)
                        if t>end+7200:o.update(status="unverifiable")
                    continue
                prev_status=o["status"]
                if a.footprint(span[:12])!=item["prefix"]:
                    o.update(status="revoked" if prev_status=="stable" else "invalid")
                else:
                    a.transition(o,now(),a.footprint(span[12:]))
                    if o["status"]=="stable" and "y" not in o:
                        o.update(y=a.label(span[12:],item),observed=now())
                        if "context" in item:
                            o.update(context=item["context"],forecast=self.block(u)["z"][item["i"],k].copy())
                if o["status"] in ("revoked","invalid"):
                    s["changes"].append((key,now()))
                    rebuild |= "batch" in o
        return rebuild


    def train(self,ids,seq):
        if not ids:return
        s=self.s
        x,c,k,y=[],[],[],[]
        for key in ids:
            t,n,h=key
            block=self.block(t)
            i=block["items"][n]["i"]
            x.append(block["x"][i])
            c.append(block["c"][i])
            k.append(h)
            y.append(s["ledger"][key]["y"])
        recall=self.bank["recall"]
        ix=(np.arange(len(ids)//10)+seq*137)%len(recall[0])
        x,c,k,y=[torch.as_tensor(np.concatenate((np.stack(vals),r[ix])),device="cuda")
                 for vals,r in zip((x,c,k,y),recall)]
        z=self.net.train()(x,c)[torch.arange(len(k),device="cuda"),k]
        loss=(nn.functional.cross_entropy(z[:,:3],y[:,0].long())+
              nn.functional.smooth_l1_loss(z[:,3:5],y[:,1:3])+
              .5*nn.functional.smooth_l1_loss(z[:,5:],y[:,3:]))
        import copy
        last=copy.deepcopy(dict(net=self.net.state_dict(),opt=self.opt.state_dict()))
        self.opt.zero_grad(set_to_none=True)
        loss.backward()
        grad=nn.utils.clip_grad_norm_(self.net.parameters(),1.)
        if torch.isfinite(grad) and torch.isfinite(loss):
            self.opt.step()
        if not torch.isfinite(grad+loss) or not all(torch.isfinite(p).all() for p in self.net.parameters()):
            memory=None
        else:memory=self.memory()
        if not memory or not np.isfinite(memory).all() or any(v>base*1.25 for v,base in zip(memory,s["baseline"])):
            save(OUT/f"rejected-{s['serial']}.pt",packed((self.net.state_dict(),self.opt.state_dict(),memory,ids)))
            self.restore(last)
            s["halt"]="memory or nonfinite"
            return
        s.update(version=s["version"]+1,last=now(),memory=memory,updates=s["updates"]+1)
        s["history"].append((seq,len(ids),len(ix),float(loss.detach()),float(grad),memory))
        for key in ids:s["ledger"][key]["batch"]=seq

    def learn(self,rebuild):
        s=self.s
        for (u,n,k),o in s["ledger"].items():
            if o["status"]=="stable" and "errors" not in o:
                block=self.block(u)
                z=block["z"][block["items"][n]["i"],k]
                y=o["y"]
                o["errors"]=(float(((a.probabilities(z[None])[0]-np.eye(3)[int(y[0])])**2).sum()),
                             float(abs(z[3:5]-y[1:3]).mean()))
        # A safety halt must also protect the accepted weights during revisions.
        if rebuild and s["halt"]:
            s["rebuild_pending"]=True
        if s["halt"]:
            self.snapshot()
            return
        if s.pop("rebuild_pending",False) or rebuild:
            self.restore(read(BASE))
            s["memory"]=s["baseline"]
            for o in s["ledger"].values():o.pop("batch",None)
            for seq,batch in enumerate(s["batches"]):
                if s["halt"]:break
                self.train([j for j in batch if s["ledger"][j]["status"]=="stable"],seq)
        ids=[j for j,o in s["ledger"].items() if o["status"]=="stable" and "batch" not in o]
        if ids and not s["halt"]:
            # Several forecast times can consolidate together after downtime.
            # One AdamW step per observed M5 cohort, never per old issuance.
            cohorts=defaultdict(list)
            for key in ids:
                cohorts[int(s["ledger"][key]["observed"]//300)].append(key)
            for when in sorted(cohorts):
                batch=sorted(cohorts[when])
                self.train(batch,len(s["batches"]))
                if s["halt"]:break
                s["batches"].append(batch)
        self.snapshot()

    def compare(self):
        s=self.s
        records=defaultdict(list)
        live=latest(DIR)
        self.amem=live["metrics"][-1]["memory"]/live["baseline"] if live["metrics"] else 1.
        self.live=live
        acount=set()
        current={}
        versions={}
        for t,h in live["files"].items():
            if t<min(self.old["seals"]):continue
            if t not in self.acache:
                path=DIR/f"forecast-{t}.pt"
                if digest(path.read_bytes())!=h:raise ValueError("A seal")
                block=read(path)
                self.reads+=1
                if not t<=block["issued"]<t+300:continue
                fixed=None
                if t>=self.anchor["saved"]:
                    with torch.no_grad():fixed=self.ref(a.inputs(block,self.anchor)).cpu().numpy()
                for i,item in enumerate(block['items']):
                    item['spr049']=float(block['x'][i,-1,8])
                block.pop("x",None)
                self.acache[t]=(block,fixed)
            block,fixed=self.acache[t]
            versions["A",t]=block["version"]
            for i,item in enumerate(block["items"]):
                n=item["n"]
                if n not in NAMES or not item["a"]:continue
                for k in (0,1):
                    acount.add((t,n,k))
                    o=live["ledger"].get((t,i,k))
                    if not o or o["status"]!="stable":continue
                    z=block["adaptive"][i,k]
                    current[t,n,k]=o,z,item
                    records["A",k].append((t,n,z,o["y"]))
                    if fixed is not None and block["version"]>self.anchor["version"]:
                        records["A0",k].append((t,n,fixed[i,k],o["y"]))
                        records["Anew",k].append((t,n,z,o["y"]))
        for key,o in s["ledger"].items():
            if o["status"]!="stable":continue
            t,n,k=key
            if t not in self.compact:
                raw=self.block(t)
                self.compact[t]={k:v for k,v in raw.items() if k not in ("x","c")}
            f=self.compact[t]
            versions["B",t]=f["version"]
            item=f["items"][n]
            i=item["i"]
            y=o["y"]
            z=f["z"][i,k]
            records["B",k].append((t,n,z,y))
            records["B0",k].append((t,n,f["frozen"][i,k],y))
            if f["version"]>0:
                records["Bnew",k].append((t,n,z,y))
                records["Bref",k].append((t,n,f["frozen"][i,k],y))
            if key in current and not o.get("conflict049"):
                aobs,az,aitem=current[key]
                if (aobs["fp"]==o["fp"] and item["prefix"]==aitem["prefix"] and
                    np.allclose([item[q] for q in ("close","cost","vol")],[aitem[q] for q in ("close","cost","vol")],atol=1e-10) and np.allclose(y,aobs["y"],atol=1e-5)):
                    records["pairedA",k].append((t,n,az,y))
                    records["pairedB",k].append((t,n,z,y))
        keys=set(s["ledger"])
        token=(len(acount),len(keys),len(current),len(s["changes"]),len(live["anomalies"]),
               len(records["B",0]),tuple(len(v) for v in records.values()),int(now()//300))
        if getattr(self,"compared",None)==token:return self.last_result
        result=dict(common=len(keys&acount),onlyA=len(acount-keys),onlyB=len(keys-acount),scores={})
        for (name,k),rows in records.items():
            t,n,z,y=map(np.array,zip(*rows))
            report=result["scores"][name+str(H[k])]={}
            for days in (1,7,30,0):
                ix=t>=now()-days*DAY if days else np.ones(len(t),bool)
                if not ix.any():continue
                report[str(days)]=dict(**b.metrics(z[ix],y[ix]),times=len(np.unique(t[ix])),days=len(np.unique(t[ix]//DAY)),
                      first=int(t[ix].min()),last=int(t[ix].max()))
            source=name[-1] if name.startswith("paired") else name[0]
            ver=np.array([versions[source,int(u)] for u in t])
            report["version"]={str(v):b.metrics(z[ver==v],y[ver==v]) for v in np.unique(ver)}
            for axis,values in (("symbol",n),("group",np.array([prev.ev.group(CAT[v]) for v in n]))):
                report[axis]={v:b.metrics(z[values==v],y[values==v]) for v in np.unique(values)}
        from trl043 import contrasts
        contrasts(result)
        dump(OUT/"scores.json",result)
        self.compared,self.last_result=token,result
        return result

    def display(self,mode,scores):
        s=self.s
        count=Counter(o["status"] for o in s["ledger"].values())
        learned=Counter(H[k] for (t,n,k),o in s["ledger"].items() if "batch" in o)
        legacy=Counter(o["status"] for (t,n,k),o in s["ledger"].items() if t in self.old["seals"])
        pending=sum(count[k] for k in ("waiting","provisional","missing","revised"))
        lines=[f"B {mode} v{s['version']} cp{s['serial']} AdamW {self.steps()} {s['halt'] or 'OK'}",
               f"B {len(s['ledger'])} appresi {sum(learned.values())} pend {pending} rev {count['revoked']} mem {s['memory'][0]:.3f} {stamp(s['last']) if s['last'] else '-'}"]
        for h in sorted(H):
            r=scores["scores"].get("B"+str(h),{}).get("0")
            lines.append(f"B {h}m n{r['count']} S/F/L {'/'.join(map(str,r['pred']))} Br {r['brier']:.3f} MAE {r['mae']:.2f} BA {r['balanced']:.3f}" if r else f"B {h}m attesa")
        panel=[]
        for h in (15,60):
            pair=[scores["scores"].get(v+str(h),{}).get("0") for v in ("pairedA","pairedB")]
            if all(pair):panel.append(f"{h}m n{pair[0]['count']} Br A/B {pair[0]['brier']:.3f}/{pair[1]['brier']:.3f}")
        report=dict(lines=lines,pair=panel,at=now(),pid=os.getpid(),legacy=legacy,counts=count,learned=learned,
                    serial=s["serial"],step=self.steps(),starts=s["starts"],restored=s["restored"],
                    memory=s["memory"],baseline=s["baseline"],updates=s["updates"],cursor=s["cursor"],
                    analyzed=len(self.block(s["cursor"])["items"]) if s["cursor"] else 0,
                    excluded=s.get("excluded",{}),vram=torch.cuda.max_memory_allocated(),ram=a.psutil.Process().memory_info().rss)
        dump(OUT/"status.json",report)
        try:legacy_panel=load(DIR/"status.json")
        except (OSError,ValueError):legacy_panel=dict(at=0,lines=[""]*9)
        left=legacy_panel["lines"][:]
        for j,h in enumerate((15,60)):
            r=scores["scores"].get("A"+str(h),{}).get("0")
            if r:left[5+j]=f"A {h}m S/F/L {'/'.join(map(str,r['pred']))} Br {r['brier']:.3f} MAE {r['mae']:.2f} BA {r['balanced']:.3f}"
        if hasattr(self,"amem"):left[4]+=f" mem {self.amem-1:+.1%}"
        lines[0]+=f" mem max {max(v/w for v,w in zip(s['memory'],s['baseline']))-1:+.1%}"
        left[3]+=f" revocati {legacy_panel.get('status',{}).get('revoked',0)}"
        left[8]=" | ".join(panel) or "Attesa confronto"
        left[0]=f"A {left[0]} B simboli {report['analyzed']}"
        if now()-legacy_panel["at"]>300:left[0]="A SCADUTO"
        dest=a.TERMINAL/"MQL5/Files"
        text="\r\n".join(f"{l:<72} | {r}" for l,r in zip(left,lines))+"\r\n"+str(int(time.time()))
        save(dest/"TRL042.txt",text.encode("ascii","replace"))
        print(lines[:2],legacy,panel,flush=True)

    def loop(self):
        import MetaTrader5 as m
        self.snapshot()
        attempted=checked=0
        scores={}
        while not STOP.exists() and not a.HALT:
            try:
                if not any(p.info["exe"] and Path(p.info["exe"])==a.TERMINAL/"terminal64.exe"
                           for p in a.psutil.process_iter(["exe"])):raise ConnectionError("Offline")
                if not m.initialize(str(a.TERMINAL/"terminal64.exe"),portable=True,timeout=15000):raise ConnectionError("Offline")
                a.synchronized(m)
                t=int(now()//300)*300
                if t<a.END and now()-t>=12 and (now()-checked>=63 or attempted<t):
                    from trl043 import update
                    self.reads=0
                    start=time.monotonic()
                    attempted=t
                    if self.s["cursor"]<t:self.issue(m,t)
                    acquired=time.monotonic()
                    rebuild=self.inspect(m,t)
                    inspected=time.monotonic()
                    checked=now()
                    try:
                        scores=self.compare()
                        timed=dict(acquire=acquired-start,inspect=inspected-acquired,compare=time.monotonic()-inspected)
                    except Exception:
                        import traceback
                        traceback.print_exc()
                        scores={"scores":{}}
                    self.learn(rebuild)
                    if scores["scores"]:
                        try:
                            update(self,m,t,timed)
                            self.snapshot()
                            print("timing",timed,flush=True)
                        except Exception:
                            import traceback
                            traceback.print_exc()
                    self.display("online",scores)
                elif t>=a.END:self.display("riserva",scores or {"scores":{}})
            except (ConnectionError,RuntimeError) as exc:
                print(exc,flush=True)
                m.shutdown()
                self.display("attesa",scores or {"scores":{}})
            for _ in range(10):
                if STOP.exists() or a.HALT:break
                time.sleep(1)
        self.snapshot()
        self.display("fermo",scores or {"scores":{}})
        m.shutdown()


def run():
    import msvcrt
    with (OUT/"update.lock").open("a+b") as lock:
        lock.seek(0)
        msvcrt.locking(lock.fileno(),msvcrt.LK_NBLCK,1)
        STOP.unlink(missing_ok=True)
        Candidate().loop()
