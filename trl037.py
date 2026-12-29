"""EXP-042. Bounded prequential measurement, no orders or background service."""
import io
import json
import time
from pathlib import Path
from trl027 import features, TF, Shared, torch, nn, np, date
from trl027_data import connect, guard, save, ROOT, datetime, timezone
from trl034 import clean, OUT
from trl035 import STATE, read, digest

PARENT="12e64e28978ef3e91441866eb91d11526b289be645546940c7a96098b97eacad"
START=date("12-29")+13*3600+40*60
OFFSET=7200
FIRST=START+3600
SECOND=FIRST+3900
END=date("12-31")+86400
FILE=OUT/"prospective.pt"


def now():
    return time.time()+OFFSET


def wait(t):
    if not START<=t<END:
        raise ValueError("Reserved window")
    while now()<t+8:
        time.sleep(min(30,t+8-now()))


def clock_guard(m):
    guard(m)
    ticks=[m.symbol_info_tick(n) for n in ("EURUSD","BTCUSD","XAUUSD")]
    if sum(t is not None and abs(t.time-now())<45 for t in ticks)<2:
        raise RuntimeError("Server time or feed unavailable")


def bars(m,n,tf,stop):
    seconds=TF[tf]*60
    if not seconds or stop-START<seconds:
        return None
    if not START<stop<END or stop>now():
        raise ValueError("Time fence")
    stamp=lambda t:datetime.fromtimestamp(t,timezone.utc)
    r=m.copy_rates_range(n,getattr(m,"TIMEFRAME_"+tf),stamp(START),stamp(stop-seconds))
    if r is None or m.last_error()[0]!=1:
        return None
    return clean(r[(r["time"]>=START)&(r["time"]+seconds<=stop)])


def continuous(r,t):
    return r is not None and len(r)>=12 and np.array_equal(
        r["time"][-12:],np.arange(t-3600,t,300))


def footprint(r):
    h=b"".join(r[k].tobytes() for k in r.dtype.names)
    return digest(h)


def sample(m,names,decision,cat):
    rows={}
    for n in names:
        spec=m.symbol_info(n)
        if spec is None or any(getattr(spec,k)!=cat[n][k] for k in
                ("trade_tick_size","trade_contract_size","volume_min","currency_profit")):
            continue
        r=bars(m,n,"M5",decision)
        if continuous(r,decision):
            rows[n]=r
    total=np.zeros((decision-START)//300+1)
    count=np.zeros_like(total)
    for r in rows.values():
        idx=(r["time"][1:]-START)//300+1
        good=np.diff(r["time"])==300
        np.add.at(total,idx[good],np.diff(np.log(r["close"]))[good])
        np.add.at(count,idx[good],1)
    cross=total/np.maximum(count,1)
    seq=[]
    masks=[]
    for n,r in rows.items():
        src={tf:bars(m,n,tf,decision) for tf in TF if tf!="M5"}
        x=features(n,cat[n],r,cross,sources=src,origin=START)[0][-12:]
        seq.append(x)
        masks.append(x[-1,26::8])
    if len(seq)<2:
        raise RuntimeError("Insufficient M5 sequences")
    return dict(names=list(rows),x=np.stack(seq),prefix={n:footprint(r) for n,r in rows.items()},
                masks=np.sum(masks,axis=0).tolist(),decision=decision)


def outcomes(m,block,cat):
    decision=block["decision"]
    ids=[]
    labels=[]
    rejected={}
    for i,n in enumerate(block["names"]):
        r=bars(m,n,"M5",decision+3600)
        if not continuous(r,decision+3600):
            rejected[n]="missing"
            continue
        if footprint(r[:-12])!=block["prefix"][n]:
            rejected[n]="revision"
            continue
        y=features(n,cat[n],r,np.zeros((decision-START)//300+13),sources={},origin=START)[1]
        ids.append(i)
        labels.append(y[-13])
    if len(ids)<2:
        raise RuntimeError("Insufficient mature cases")
    return ids,np.stack(labels),rejected


def store(state):
    buf=io.BytesIO()
    torch.save(state,buf)
    raw=buf.getvalue()
    save(FILE,bytes.fromhex(digest(raw))+raw)


def model(s):
    net=Shared(106).cuda()
    net.load_state_dict(s["net"])
    return net


def inputs(block,parent):
    return torch.as_tensor(np.clip((block["x"]-parent["mu"])/parent["std"],-8,8),
                           dtype=torch.float32,device="cuda")


def measure(p,y):
    probs=torch.softmax(p[:,1,:3],1)
    truth=y[:,1,0].long()
    brier=((probs-nn.functional.one_hot(truth,3))**2).sum(1)
    return dict(brier=float(brier.mean()),correct=int((probs.argmax(1)==truth).sum()),
                mae=float((p[:,1,3:5]-y[:,1,1:3]).abs().mean()))


def update(net,opt,x,y):
    p=net.train()(x)
    ce=nn.functional.cross_entropy(p[:,:,:3].reshape(-1,3),y[:,:,0].long().flatten())
    reg=nn.functional.smooth_l1_loss(p[:,:,3:],y[:,:,1:],reduction="none")
    loss=ce+.5*reg[:,:,:2].mean()+.5*reg[:,:,2:].mean()
    opt.zero_grad(set_to_none=True)
    loss.backward()
    norm=nn.utils.clip_grad_norm_(net.parameters(),1.,error_if_nonfinite=True)
    opt.step()
    return float(loss.detach()),float(norm)


def run():
    if digest(STATE.read_bytes())!=PARENT:
        raise ValueError("Changed parent")
    parent=read(STATE)
    cat=json.loads((ROOT/"catalog.json").read_bytes())
    coverage=json.loads((OUT/"coverage.json").read_bytes())
    names=sorted(n for n,v in coverage.items() if v["tier"]=="A")
    identity=digest(b"".join(Path(f).read_bytes().replace(b"\r\n",b"\n")
                             for f in (__file__,"trl027.py","trl035.py","trl034.py"))+
                    json.dumps({n:cat[n] for n in names},sort_keys=True).encode())
    state=read(FILE) if FILE.exists() else dict(parent=PARENT,identity=identity,blocks=[])
    if state["identity"]!=identity or state["parent"]!=PARENT:
        raise ValueError("Changed protocol")
    frozen=model(parent).eval()
    learner=model(state if "net" in state else parent)
    for k,t in enumerate((FIRST,SECOND)):
        if len(state["blocks"])==k:
            print("waiting for forecast",k,t,flush=True)
            wait(t)
            if now()>=t+300: raise RuntimeError("Missed forecast")
            m=connect()
            try:
                clock_guard(m)
                block=sample(m,names,t,cat)
                clock_guard(m)
            finally:
                m.shutdown()
            x=inputs(block,parent)
            with torch.no_grad():
                block["fixed"]=frozen(x).cpu()
                block["adaptive"]=learner.eval()(x).cpu()
            block["saved"]=now()
            if block["saved"]>=t+300: raise RuntimeError("Late forecast")
            state["blocks"].append(block)
            store(state)
            print("sealed",k,len(block["names"]),block["saved"],block["masks"],digest(FILE.read_bytes()),flush=True)
        block=state["blocks"][k]
        if "result" in block:
            print(k,block["result"],flush=True)
            continue
        wait(t+3600)
        m=connect()
        try:
            clock_guard(m)
            ids,y,rejected=outcomes(m,block,cat)
        finally:
            m.shutdown()
        target=torch.from_numpy(y).cuda()
        result={a:measure(block[a][ids].cuda(),target) for a in ("fixed","adaptive")}
        result.update(n=len(ids),excluded=len(rejected),observed=now())
        block.update(ids=ids,y=y,rejected=rejected,result=result)
        if k==0:
            opt=torch.optim.AdamW(learner.parameters(),lr=.001)
            prior=int(parent["opt"]["state"][0]["step"])
            opt.load_state_dict(parent["opt"])
            result["loss"],result["grad"]=update(learner,opt,inputs(block,parent)[ids],target)
            result["step"]=int(opt.state_dict()["state"][0]["step"])
            result["distance"]=sum(float((v.cpu()-parent["net"][n]).square().sum())
                                   for n,v in learner.state_dict().items())**.5
            if result["step"]!=prior+1 or not result["distance"]>0:
                raise RuntimeError("Invalid update")
            state.update(net=learner.state_dict(),opt=opt.state_dict())
        store(state)
        print(k,result,flush=True)
    if digest(STATE.read_bytes())!=PARENT:
        raise ValueError("Parent modified")


if __name__=="__main__":
    import msvcrt
    with (ROOT/"update.lock").open("a+b") as lock:
        lock.seek(0)
        msvcrt.locking(lock.fileno(),msvcrt.LK_NBLCK,1)
        run()

