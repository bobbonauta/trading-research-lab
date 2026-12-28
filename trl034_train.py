"""Resume EXP-039 only with matching feature, sample and optimizer identity."""
from trl034 import *
import trl027 as base
import math

BATCH=2048


def score(pred,true,mask):
    p=pred[mask,1]
    y=true[mask,1]
    probs=torch.softmax(p[:,:3],1).cpu().numpy()
    target=y[:,0].long().cpu().numpy()
    cm=np.bincount(target*3+probs.argmax(1),minlength=9).reshape(3,3)
    precision=cm.diagonal()/np.maximum(cm.sum(0),1)
    recall=cm.diagonal()/np.maximum(cm.sum(1),1)
    return dict(matrix=cm.tolist(),balanced=recall.mean(),precision=precision.tolist(),
                recall=recall.tolist(),f1=(2*precision*recall/np.maximum(precision+recall,1e-12)).tolist(),
                brier=float(np.square(probs-np.eye(3)[target]).sum(1).mean()),
                mean_prob=probs.mean(0).tolist(),std_prob=probs.std(0).tolist(),
                mae=(p[:,3:]-y[:,1:]).abs().mean(0).tolist())


def train(x,y,econ,ts,order,meta,identity):
    ident=hashlib.sha256(identity.encode()+Path(__file__).read_bytes().replace(b"\r\n",b"\n")).hexdigest()[:16]
    signal.signal(signal.SIGINT,base.pause)
    torch.manual_seed(27)
    np.random.seed(27)
    random.seed(27)
    device="cuda"
    net=Shared(106).cuda()
    opt=torch.optim.AdamW(net.parameters(),lr=.001)
    info=dict(version=ident,epoch=0,batch=0,steps=0,stale=0,best=1e30,curve=[],stage="fit",
              batch_size=BATCH,parameters=sum(p.numel() for p in net.parameters()),
              gpu=torch.cuda.get_device_name(),cuda=torch.version.cuda,torch=str(torch.__version__),
              unique={k:len(v) for k,v in order.items()},schema=identity)
    def path(tag):
        return OUT/f"{ident}-{tag}.pt"
    def load_state(tag,full=True):
        raw=path(tag).read_bytes()
        if hashlib.sha256(raw[32:]).digest()!=raw[:32]: raise ValueError("checksum")
        s=torch.load(io.BytesIO(raw[32:]),map_location="cpu",weights_only=False)
        if s["info"]["version"]!=ident: raise ValueError("identity")
        if s["order_hash"]!={k:hashlib.sha256(a.tobytes()).hexdigest() for k,a in order.items()}:
            raise ValueError("sample order")
        net.load_state_dict(s["net"])
        opt.load_state_dict(s["opt"])
        torch.set_rng_state(s["cpu"])
        torch.cuda.set_rng_state(s["gpu"])
        random.setstate(s["py"])
        np.random.set_state(s["np"])
        if full: info.update(s["info"])
        return s["mu"],s["std"]
    ids=order["fit"]
    slots=sorted([k for k in ("current0","current1") if path(k).exists()],
                 key=lambda k:path(k).stat().st_mtime_ns,reverse=True)
    for k in slots:
        try:
            mu,std=load_state(k)
            print("restored",ident,info["epoch"],info["batch"],info["stage"],flush=True)
            break
        except (ValueError,OSError,RuntimeError,KeyError):
            continue
    else:
        if slots: raise RuntimeError("no valid current state")
        sums=np.zeros(106)
        sq=sums.copy()
        for i in range(0,len(ids),32768):
            a=x[ids[i:i+32768]].astype(float)
            sums+=a.sum(0)
            sq+=(a*a).sum(0)
        mu=sums/len(ids)
        std=np.maximum(sq/len(ids)-mu*mu,1e-12)**.5
    for i in range(0,len(x),32768):
        a=x[i:i+32768]
        a[:]=np.clip((a-mu)/std,-8,8)
    def checkpoint(tag=None):
        torch.cuda.synchronize()
        info.update(vram=torch.cuda.max_memory_allocated(),rss=psutil.Process().memory_info().rss,
                    peak_ram=psutil.Process().memory_info().peak_wset)
        if tag is None:
            info["slot"]=1-info.get("slot",1)
            tag="current"+str(info["slot"])
        buf=io.BytesIO()
        torch.save(dict(net=net.state_dict(),opt=opt.state_dict(),info=info,mu=mu,std=std,py=random.getstate(),
                        np=np.random.get_state(),cpu=torch.get_rng_state(),gpu=torch.cuda.get_rng_state(),
                        order_hash={k:hashlib.sha256(a.tobytes()).hexdigest() for k,a in order.items()},
                        cursors={n:v.get("samples") for n,v in coverage.items() if v.get("samples")}),buf)
        raw=buf.getvalue()
        save(path(tag),hashlib.sha256(raw).digest()+raw)
        dump(OUT/"progress.json",info)
    coverage=json.loads((OUT/"coverage.json").read_bytes())
    X=torch.from_numpy(x).cuda()
    Y=torch.from_numpy(y).cuda()
    A=torch.from_numpy(econ).cuda()
    offsets=torch.arange(-11,1,device=device)
    def forward(j):
        with torch.autocast("cuda",dtype=torch.bfloat16,enabled=torch.cuda.is_bf16_supported()):
            p=net(X[j[:,None]+offsets]).float()
        y0=Y[j]
        mask=A[j]
        ce=nn.functional.cross_entropy(p[:,:,:3].reshape(-1,3),y0[:,:,0].long().flatten(),reduction="none").reshape(-1,2)
        reg=nn.functional.smooth_l1_loss(p[:,:,3:],y0[:,:,1:],reduction="none")
        loss=((ce.mean(1)+.5*reg[:,:,:2].mean((1,2)))*mask).sum()/mask.sum().clamp(min=1)+.5*reg[:,:,2:].mean()
        return p,loss
    @torch.no_grad()
    def monitor():
        net.eval()
        val=torch.from_numpy(order["monitor"]).cuda()
        output=[]
        losses=[]
        for j in val.split(BATCH):
            p,l=forward(j)
            output.append(p)
            losses.append(l*len(j))
        return dict(loss=float(sum(losses)/len(val)),**score(torch.cat(output),Y[val],A[val]))
    def epoch(indices):
        net.train()
        train_ids=torch.from_numpy(indices).cuda()
        total=torch.tensor(info.get("partial",0.),device=device,dtype=torch.float64)
        grad=total.new_tensor(info.get("grad",0.))
        last=time.monotonic()
        for i in range(info["batch"],len(indices),BATCH):
            j=train_ids[i:i+BATCH]
            opt.zero_grad(set_to_none=True)
            _,loss=forward(j)
            loss.backward()
            g=nn.utils.clip_grad_norm_(net.parameters(),1.)
            opt.step()
            grad+=g.detach()
            total+=loss.detach()*len(j)
            info.update(batch=i+len(j),steps=info["steps"]+1)
            if time.monotonic()-last>150 or base.HALT or (OUT/"pause").exists() or info["steps"]==100:
                info.update(partial=float(total),grad=float(grad))
                checkpoint()
                last=time.monotonic()
                if base.HALT or (OUT/"pause").exists(): raise SystemExit("Paused")
                if info["steps"]==100:
                    load_state("current"+str(info["slot"]))
                    info["batch_restore"]=info["batch"]
        info.update(batch=0,partial=0.,grad=0.)
        return float(total/len(indices)),float(grad/math.ceil(len(indices)/BATCH))
    while info["stage"]=="fit":
        t=time.monotonic()
        loss,g=epoch(ids)
        val=monitor()
        sec=time.monotonic()-t
        info["epoch"]+=1
        info["curve"].append(dict(train=loss,grad=g,seconds=sec,rate=len(ids)/sec,**val))
        print(ident,info["epoch"],loss,val["loss"],val["balanced"],sec,flush=True)
        if val["loss"]<info["best"]-.001:
            info.update(stale=0,best=val["loss"],best_epoch=info["epoch"])
            checkpoint("best")
        else:
            info["stale"]+=1
        if info["stale"]>=10 or info["epoch"]>=100:
            info.update(stage="increment",stop="patience" if info["stale"]>=10 else "limit")
            load_state("best",False)
            info["before"]=monitor()
        checkpoint()
    if info["stage"]=="increment":
        new=order["increment"]
        replay=ids[np.linspace(0,len(ids)-1,len(new)//10,dtype=int)]
        assert len(new) and ts[replay].max()<ts[new].min() and len(np.unique(new))==len(new)
        t=time.monotonic()
        prev=info["steps"]
        loss,g=epoch(np.r_[replay,new])
        info.update(stage="frozen",new=len(new),history=len(replay),after=monitor(),increment_loss=loss,
                    increment_grad=g,increment_seconds=time.monotonic()-t,prior_steps=prev)
        checkpoint("frozen")
        checkpoint()
    net.eval()
    with torch.no_grad():
        j=torch.from_numpy(ids[:32]).cuda()
        before=forward(j)[0]
        load_state("frozen")
        assert torch.equal(before,forward(j)[0])
    info["restored"]=True
    dump(OUT/"progress.json",info)
    print("frozen",ident,info["steps"],flush=True)
    return net,ident
