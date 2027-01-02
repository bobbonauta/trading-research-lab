"""EXP-052 offline chronological replay."""
import datetime, gc, json, time
from pathlib import Path
import numpy as np
import psutil
from scipy.stats import rankdata
from torch.nn import functional as F
from trl045 import a,b,prev,DIR,OUT,sha,read,load,status,digest,torch,NAMES,CAT,INC,CAL,LIMIT,DAY,FIT,MON

DEST=b.ROOT/'052'
H=prev.H
OFFSETS=np.arange(-11,1)

def targets(data,df):
    y,due=prev.targets(data,df)
    m=np.zeros(due.shape)
    excluded={}
    for j,(n,r) in enumerate(data[1].items()):
        ids=np.flatnonzero(df.s==j)
        first=df.i[ids]
        gaps=np.r_[0,np.cumsum(np.diff(r['time'])!=300)]
        for k,h in enumerate(H):
            end=first+h//5
            safe=np.minimum(end,len(r)-1)
            ok=(end==safe)&(gaps[first]==gaps[safe])&(r['time'][safe]+300==df.t[ids]+60*h)
            bad=ids[~ok&(due[ids,k]<LIMIT)]
            for tag,lo,hi in [('fit',b.START,FIT),('monitor',FIT,MON),('June',MON,INC),('July',INC,CAL),('development',CAL,LIMIT)]:
                take=bad[(df.t[bad]>=lo)&(df.t[bad]<hi)]
                if len(take):excluded[f'{tag}/{n}/{h}']=len(take)
            due[ids[~ok],k]=LIMIT+DAY
            m[ids,k]=(r['close'][safe]-df.price[ids])/df.vol[ids]
    return y,due,m,excluded

def recall(data,df,ctx,eligible,m):
    y,due=prev.targets(data,df)
    rng=np.random.default_rng(47)
    pairs=[]
    for k in range(len(H)):
        ix=np.flatnonzero((df.t>=b.START)&(due[:,k]<FIT))
        group=(((df.s[ix]*12+(df.t[ix]-b.START)//(14*DAY))*6+df.regime[ix])*3+y[ix,k,0]).astype(int)
        order=rng.permutation(len(ix))
        ids=ix[order[np.unique(group[order],return_index=True)[1]]]
        pairs.extend((i,k) for i in ids)
    rng.shuffle(pairs)
    i,k=np.array(pairs[:8192]).T
    bank=read(OUT/'memory.pt')
    x,c,h,t=bank['recall']
    g=df.g[i,None]+OFFSETS
    assert np.array_equal(data[3][g],x) and np.array_equal(ctx[g],c)
    assert np.array_equal(k,h) and np.array_equal(y[i,k],t)
    valid=eligible[i,k]<FIT
    groups=[np.flatnonzero(valid&(k==j)&(t[:,0]==l)) for j in range(7) for l in range(3)]
    groups=[g for g in groups if len(g)]
    rotation=np.array([g[q] for q in range(max(map(len,groups))) for g in groups if q<len(g)])
    return (x,c,h,t,m[i,k],rotation),bank['audit']

def economic(z,cost):
    u=(z[...,3].astype(float)-z[...,4])*.5
    z=z.copy()
    z[...,3]=u-cost
    z[...,4]=-u-cost
    return z,u

def audit(net,bank):
    x,c,k,y=bank
    with torch.no_grad():
        raw=np.concatenate([net(torch.from_numpy(x[i:i+2048]).cuda(),torch.from_numpy(c[i:i+2048]).cuda()).cpu().numpy()
                            for i in range(0,len(x),2048)])
    pred,_=economic(raw[np.arange(len(k)),k],-y[:,1:3].astype(float).mean(1))
    groups=[('all',k>=0)]+[(str(h),k==j) for j,h in enumerate(H)]+[(f'class{j}',y[:,0]==j) for j in range(3)]
    return {n:{f:b.metrics(pred[g],y[g])[f] for f in ('brier','mae','count')} for n,g in groups if g.any()}

def train(net,opt,data,df,ctx,y,due,m,bank,audit_bank,report):
    forecast=np.empty((int((df.t>=INC).sum()),7,7),np.float32)
    positions=np.cumsum(df.t>=INC)-1
    states=[]
    trained=0
    recall_pos=0
    x,c,k,target,move,rotation=bank
    net.eval()
    reference=audit(net,audit_bank)
    report['memoryStart']=reference
    report['days']={}
    for day in range(MON,LIMIT,DAY):
        if day>=INC:
            ids=np.flatnonzero((df.t>=day)&(df.t<day+DAY))
            z=b.predict(net,data,df,ctx,ids)
            forecast[positions[ids]]=z
            states.append({n:w.detach().cpu().clone() for n,w in net.state_dict().items()})
        else:z=None
        valid=(due>=day)&(due<day+DAY)&(df.t[:,None]>=MON)
        ids=np.flatnonzero(valid.any(1))
        ids=ids[np.argsort(df.t[ids],kind='stable')]
        daily=dict(n=int(valid.sum()),seal=None if z is None else digest(z.tobytes()),steps=0,diagnostic=None)
        report['days'][day]=daily
        if report.get('halt') or not len(ids):continue
        from copy import deepcopy
        accepted_net=deepcopy(net.state_dict())
        accepted_opt=deepcopy(opt.state_dict())
        sums=np.zeros(3)
        n_total=0
        net.train()
        try:
            for start in range(0,len(ids),1200):
                rows=ids[start:start+1200]
                mask=valid[rows]
                count=int(mask.sum())
                n_recall=count//10
                rid=rotation[(recall_pos+np.arange(n_recall))%len(rotation)]
                recall_pos+=n_recall
                g=df.g[rows,None]+OFFSETS
                features=np.concatenate([data[3][g],x[rid]])
                context=np.concatenate([ctx[g],c[rid]])
                assert len(features)<=2048
                logits=net(torch.from_numpy(features).cuda(),torch.from_numpy(context).cuda())
                z=torch.cat((logits[:len(rows)][torch.from_numpy(mask).cuda()],
                    logits[len(rows):][torch.arange(n_recall,device='cuda'),torch.from_numpy(k[rid]).cuda()]))
                labels=torch.from_numpy(np.concatenate([y[rows][mask],target[rid]])).cuda()
                motion=torch.from_numpy(np.concatenate([m[rows][mask],move[rid]])).cuda()
                u=(z[:,3].double()-z[:,4].double())*.5
                parts=torch.stack((F.cross_entropy(z[:,:3],labels[:,0].long(),reduction='none'),
                    F.smooth_l1_loss(u.asinh(),motion.asinh(),reduction='none'),
                    .5*F.smooth_l1_loss(z[:,5:],labels[:,3:],reduction='none').mean(1)),1)
                means=parts.mean(0)
                if start==0:
                    params=list(net.base.gru.parameters())+list(net.context.parameters())
                    gradients=torch.stack([torch.cat([p.flatten() for p in torch.autograd.grad(loss,params,retain_graph=True)]) for loss in means])
                    total=gradients.sum(0)
                    classes=labels[:,0]
                    daily['diagnostic']=dict(norm=gradients.norm(dim=1).tolist(),total=total.norm().item(),
                        cos=F.cosine_similarity(gradients,total[None]).tolist(),
                        classes={int(j):[int((classes==j).sum()),parts[classes==j].mean(0).detach().tolist()] for j in classes.unique()})
                loss=means.sum()
                if not torch.isfinite(loss):raise ArithmeticError('nonfinite loss')
                opt.zero_grad(set_to_none=True)
                loss.backward()
                torch.nn.utils.clip_grad_norm_(net.parameters(),1.,error_if_nonfinite=True)
                opt.step()
                daily['steps']+=1
                n_total+=len(z)
                sums+=means.detach().cpu().numpy()*len(z)
                time.sleep(.025)
            net.eval()
            memory=audit(net,audit_bank)
            daily['memory']=memory
            daily['loss']=(sums/n_total).tolist()
            if any(not np.isfinite(memory['all'][key]) or memory['all'][key]>1.25*reference['all'][key] for key in ('mae','brier')):
                raise ArithmeticError('memory protection')
            trained+=daily['steps']
        except (ArithmeticError,RuntimeError) as e:
            net.load_state_dict(accepted_net)
            opt.load_state_dict(accepted_opt)
            report['halt']=[day,str(e)]
        net.eval()
        daily['elapsed']=time.monotonic()-report['timer']
        daily['adamw']=int(next(iter(opt.state.values()))['step'])
        print(day,daily['n'],daily['adamw'],daily.get('loss'),report.get('halt'),flush=True)
    report['updates']=trained
    report['memoryEnd']=audit(net,audit_bank)
    return forecast,states


def compare(df,m,due,z,original,names):
    from trl046 import rho
    result={}
    for k,h in enumerate(H):
        ids=np.flatnonzero((df.t>=CAL)&(due[:,k]<LIMIT))
        motion=m[ids,k]
        raw=z[ids,k]
        ref=original[ids,k]
        cost=df.cost[ids]
        estimates=[(v[:,3].astype(float)-v[:,4])*.5 for v in (raw,ref)]
        errors=[abs(v-motion) for v in estimates]
        delta=errors[0]-errors[1]
        row=dict(n=len(ids),days={},symbols={},groups={},metrics=[])
        for name,group in [('days',df.day[ids]),('symbols',df.s[ids]),('regime',df.regime[ids]),
                           ('class',1+(motion>cost).astype(int)-(motion< -cost).astype(int))]:
            dst=row[name] if name in row else row['groups'].setdefault(name,{})
            for g in np.unique(group):
                take=group==g
                dst[names[g] if name=='symbols' else int(g)]=[int(take.sum()),float(delta[take].sum()),float(errors[1][take].sum())]
        truth=np.column_stack([1+(motion>cost).astype(int)-(motion< -cost).astype(int),motion-cost,-motion-cost,
                               np.zeros((len(ids),2))])
        for v,u,e in zip((raw,ref),estimates,errors):
            metrics=b.metrics(v,truth)
            selected=v[:,:3].argmax(1)
            row['metrics'].append(dict(motionMAE=e.mean(),motionBias=(u-motion).mean(),motionRho=rho(u,motion),
                netMAE=metrics['mae'],brier=metrics['brier'],ece=metrics['ece'],confusion=metrics['matrix'],
                sign=(np.sign(u)==np.sign(motion)).mean(),
                netRho=[rho(v[:,3+i],truth[:,1+i]) for i in range(2)],
                selected={j:[int((selected==j).sum()),float(e[selected==j].mean()) if (selected==j).any() else None]
                          for j in (0,1,2)},errorQuantiles=np.percentile(e,[50,90,99,100]).tolist()))
        result[h]=row
    days={}
    for h in result.values():
        for d,row in h['days'].items():days[d]=np.array(row)+days.get(d,0)
    total=sum(days.values())
    blocks=[days.get(d,np.zeros(3))+days.get(d+1,np.zeros(3)) for d in range(CAL//DAY,LIMIT//DAY,2)]
    blocks=np.array([v for v in blocks if v[0]])
    summary=dict(n=int(total[0]),delta=total[1]/total[0],relative=total[1]/total[2],blocks=len(blocks))
    if len(blocks)>=10:
        ids=np.random.default_rng(52).integers(len(blocks),size=(10000,len(blocks)))
        summary['ci']=np.percentile(blocks[ids,1].sum(1)/blocks[ids,0].sum(1),[2.5,97.5]).tolist()
    return dict(byHorizon=result,summary=summary)

def simulate(data,df,y,due,forecasts):
    names=list(data[0])
    cats=[prev.ev.group(CAT[n]) for n in names]
    groups=[sorted(set(cats)).index(c) for c in cats]
    left=prev.schedule(df,names)
    results={}
    for tag,z in forecasts.items():
        score=np.full(len(df),-np.inf)
        chosen=np.zeros(len(df),int)
        side=np.zeros(len(df),int)
        filters={}
        for k,h in enumerate(H):
            r=prev.calibration(df,h,z[:,k],y[:,k],due[:,k],groups)
            invalid=(left<h*60)|(due[:,k]>=LIMIT)|(h==1440)
            r['score'][invalid]=-np.inf
            take=r['score']>score
            score[take]=r['score'][take]
            chosen[take]=h
            side[take]=r['side'][take]-1
            filters[h]=np.bincount(r['status'][df.t>=CAL],minlength=13).tolist()
        ev,plans=prev.event_book(df,data[0],chosen,side,score)
        for stress in (False,True):
            # The canonical tick archives contain hashes, rather than raw ticks.
            class Unavailable:
                def get(self,*args):return None
                def convert(self,*args):raise LookupError('ticks unavailable offline')
            book=prev.ev.simulate(ev,*data[:2],Unavailable(),False,stress,False,plans=plans,cutoff=LIMIT)
            s=book['stats']
            assert abs(s['net']+s['costs']-s['gross'])<1e-6
            book['missing']=sum(c['missing_ticks'] for c in book['counters'].values())
            results[tag+str(int(stress))]=dict(stats=s,missing=book['missing'],plans=len(plans),filters=filters)
        print(tag, len(plans), results[tag+'0']['missing'],flush=True)
    return results

def run():
    assert not DEST.exists()
    psutil.Process().nice(psutil.BELOW_NORMAL_PRIORITY_CLASS)
    torch.manual_seed(27)
    torch.set_num_threads(2)
    assert '4070 SUPER' in torch.cuda.get_device_name()
    report=dict(before=[status(p)[1] for p in (DIR,OUT)],timer=time.monotonic())
    paths=[Path('trl047.py'),b.OUT/'best.pt',b.OUT/'dated.pt',b.OUT/'fit.json',b.OUT/'forecast.npz',
           OUT/'memory.pt',OUT/'cross051.json',b.OUT/'economics.json']
    report['hashes']={str(p):sha(p) for p in paths}
    now=datetime.datetime.now().astimezone().isoformat()
    with open('EXPERIMENTS.md','a',encoding='utf8') as f:
        f.write('\n### EXP-052 | Preregistrazione '+now+'\n\n')
        f.write('Ordine 11f2b5c, base c9f547a, una configurazione. Best EXP-046 antecedente a giugno, AdamW ereditato 0.001, seed 27. Un passaggio al giorno sugli esiti maturi del giorno, coorti ordinate, fino a 1200 nuove righe e richiamo floor(n/10) delle etichette (massimo 2040 righe totali). Rotazione per durata e classe sul banco fit verificato. Loss CE + SmoothL1(asinh(u),asinh(m)) + 0.5 media escursioni; clipping globale 1. Diagnostica primo lotto di ogni giorno. Audit a ogni giorno, rollback al precedente accettato e stop aggiornamenti con non finiti o peggioramento aggregato >25%. Giugno aggiornamenti, luglio calibrazione, agosto-15 settembre sviluppo. Due universi separati. Bootstrap descrittivo blocchi di due giorni seed 52, 10000 repliche. Usare simulatore originale e registrare quote indisponibili. Costo simmettrico al segnale e target float64. Nessun accesso al 2028.\n\n')
        for p,h in report['hashes'].items():f.write('- '+p.replace(chr(92),'/')+' '+h+'\n')
    DEST.mkdir()
    parent=read(b.OUT/'best.pt')
    next_state=read(b.OUT/'dated.pt')
    end=read(b.OUT/'candidate.pt')
    fit=load(b.OUT/'fit.json')
    assert parent['schema']==b.schema() and parent['version']==46 and parent['epoch']==fit['best']
    step=lambda s:int(next(iter(s['opt']['state'].values()))['step'])
    assert 0<step(parent)<step(end)==fit['trained_steps']
    assert any(not torch.equal(parent['net'][k],next_state[0][k]) for k in parent['net'])
    report['parent']={'epoch':parent['epoch'],'steps':step(parent),'endOriginal':step(end),'identity':parent['identity']}
    net,_=b.restore()
    opt=torch.optim.AdamW(net.parameters(),lr=.001)
    net.load_state_dict(parent['net'])
    opt.load_state_dict(parent['opt'])
    assert all(v['lr']==.001 for v in opt.param_groups)
    scale=parent['mu'],parent['std']
    report['universes']={}
    for names in (NAMES,b.additional()):
        data,df,ctx,_=b.prepare(names,scaler=scale,diagnose=False,persist=False)
        y,due,m,excluded=targets(data,df)
        key=str(len(names))
        section=report['universes'][key]={'excluded':excluded}
        assert np.isfinite(m).all() and np.all(df.vol>0)
        valid=due<LIMIT
        assert np.allclose(np.sinh(np.arcsinh(m[valid])),m[valid],atol=1e-10)
        assert np.allclose(df.cost,df.spread+df.slip+df.fee)
        section['floor']=int((df.vol<=df.tick).sum())
        section['saturated']=int((abs(data[3])>=8).sum())
        if names==NAMES:
            assert digest(data[3].tobytes())==parent['identity']
            assert all(np.array_equal(u,v) for u,v in zip(scale,(end['mu'],end['std'])))
            bank,audit_bank=recall(data,df,ctx,due,m)
            forecast,states=train(net,opt,data,df,ctx,y,due,m,bank,audit_bank,report)
            from trl038 import packed
            (DEST/'states.pt').write_bytes(packed(dict(dated=states,net=net.state_dict(),opt=opt.state_dict())))
            with (DEST/'training.json').open('x') as f:json.dump(report,f,default=lambda v:v.item(),allow_nan=False)
        mask=df.t>=INC
        df,y,due,m=df[mask],y[mask],due[mask],m[mask]
        if names==NAMES:
            with np.load(b.OUT/'forecast.npz') as f:
                assert str(f['identity'])==parent['identity']
                original=f['corrected']
            for day,h in zip(range(INC,LIMIT,DAY),fit['forecasts'],strict=True):
                assert digest(original[df.day==day//DAY].tobytes())==h
        else:
            forecast=np.empty((len(df),7,7),np.float32)
            original=np.empty_like(forecast)
            expected=load(OUT/'cross051.json')['versions']
            for day,w,v in zip(range(INC,LIMIT,DAY),states,next_state,strict=True):
                ids=np.flatnonzero(df.day==day//DAY)
                if not len(ids):continue
                for target,weight in ((original,v),(forecast,w)):
                    net.load_state_dict(weight)
                    target[ids]=b.predict(net,data,df,ctx,ids)
                    time.sleep(.04)
                assert digest(original[ids].tobytes())==expected[str(day)]
        exp,_=economic(forecast,df.cost[:,None])
        section.update(compare(df,m,due,exp,original,names))
        section['economic']=simulate(data,df,y,due,{'original':original,'experimental':exp})
        print(key,section['summary'],flush=True)
        with (DEST/f'{key}.json').open('x') as f:json.dump(section,f,default=lambda v:v.item(),allow_nan=False)
        del data,df,ctx,y,due,m,forecast,original,exp
        gc.collect()
    report['memoryOriginal']=audit_original(end)
    report['after']=[status(p)[1] for p in (DIR,OUT)]
    report['gpuPeak']=torch.cuda.max_memory_allocated()
    assert all(sha(Path(p))==h for p,h in report['hashes'].items())
    with (DEST/'audit052.json').open('x') as f:json.dump(report,f,default=lambda v:v.item(),allow_nan=False)

def audit_original(end):
    from trl042 import infer
    x,c,k,y=read(OUT/'memory.pt')['audit']
    net,_=b.restore()
    net.load_state_dict(end['net'])
    z=infer(net,x,c)[np.arange(len(k)),k]
    groups=[('all',k>=0)]+[(str(h),k==j) for j,h in enumerate(H)]+[(f'class{j}',y[:,0]==j) for j in range(3)]
    return {n:{f:b.metrics(z[g],y[g])[f] for f in ('brier','mae','count')} for n,g in groups if g.any()}

if __name__=='__main__':
    run()
