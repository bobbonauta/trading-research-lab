"""EXP-051. Read-only economic diagnostics. Never launch operational workers."""
import datetime, gc, json, time, traceback
from collections import Counter, defaultdict
from pathlib import Path
import numpy as np
from scipy.stats import rankdata
import torch
from torch.nn import functional as F
import psutil
from trl045 import (DIR, OUT, a, b, prev, old, load, read, sha, digest, status,
                    memory, metrics, NAMES, CAT, INC, CAL, LIMIT, DAY)
from trl042 import infer

H=prev.H
ALL=NAMES+b.additional()
TICKS=np.array([CAT[n]['trade_tick_size'] for n in ALL])
GROUP=np.array([prev.ev.group(CAT[n]) for n in ALL])
DEST=OUT/'audit051.json'

def start():
    assert not DEST.exists() and len(set(ALL))==108
    psutil.Process().nice(psutil.BELOW_NORMAL_PRIORITY_CLASS)
    torch.set_num_threads(2)
    A,u=status(DIR)
    B,v=status(OUT)
    paths=[Path('trl0%d.py'%j) for j in (27,35,38,39,40,41,42,43,45,46)]
    paths += [b.OUT/n for n in ('candidate.pt','dated.pt','forecast.npz','fit.json')]
    paths += [OUT/n for n in ('initialA.pt','memory.pt','archive049.json','audit050.json','accounting.json','cost048.json')]
    hashes={str(p):sha(p) for p in paths}
    now=datetime.datetime.now().astimezone().isoformat()
    report=dict(at=now,before=[u,v],hashes=hashes,monitorStart=monitor(),errors={})
    with open('EXPERIMENTS.md','a',encoding='utf8') as f:
        f.write('\n### EXP-051 | Preregistrazione '+now+'\n\n')
        f.write('Ordine 146ffaa, base 7a831da, un tentativo offline con .venv/Scripts/python.exe -B -u trl046.py. Taglio per modello al saved nominale server del checkpoint indicato. Chiave fonte, simbolo, chiusura M5 e durata. Ledger sigillato stabile senza conflitti o revoche. B versione positiva, A successiva ad initialA per tempo e versione. Primaria media per chiave della differenza MAE B progressiva meno congelata sui due lati, anche FLAT. Bootstrap giornaliero seed 51, 10000 repliche solo con almeno 10 giorni e dipendenza compatibile. Storico B luglio 2026 calibrazione separata, 1 agosto-15 settembre sviluppo, due < limite del periodo. Fonti 46 originali e 62 ricostruite distinte. Nessun uso del 2028. Float32 originale, statistiche float64, tolleranze identita target e confronto A/B 1e-5 assoluto e relativo, input economici 1e-10 assoluto. Segno zero concorde solo con zero. Regime originale o N.D., volatilita in tick fasce 2/10/50, costo normalizzato 0.1/0.5/1/5, categoria originale. Sensibilita gradienti ultimo lotto disponibile con richiamo sui checkpoint letti, nessun passo.\n\n')
        for d,r in zip('AB',[u,v]):
            f.write(f"- {d} cp{r['serial']} saved {r['saved']} SHA-256 {r['hash']}\n")
        for p,h in hashes.items():f.write('- '+p.replace(chr(92),'/')+' '+h+'\n')
    return A,B,report

def rho(x,y):
    if len(x)<2 or not np.ptp(x) or not np.ptp(y):return None
    return float(np.corrcoef(rankdata(x),rankdata(y))[0,1])

def scalecheck(x):
    assert np.isfinite(x).all()
    return [len(x),int((abs(x)>=8).sum()),x.size]

def loss(z,y,B):
    e=abs(z[:,3:].astype(float)-y[:,1:])
    ce=np.logaddexp.reduce(z[:,:3].astype(float),axis=1)-z[np.arange(len(y)),y[:,0].astype(int)]
    v=np.r_[ce.mean(),np.where(e<1,.5*e**2,e-.5).mean(0)*([.5,.5,.25,.25] if B else [.25]*4)]
    return dict(mean=v.tolist(),share=(v/v.sum()).tolist())

def core(z,y):
    e=z[:,3:5].astype(float)-y[:,1:3]
    return dict(n=len(z),mae=abs(e).mean(),bias=e.mean(),brier=b.metrics(z,y)['brier'],
                rho=[rho(z[:,3+j],y[:,1+j]) for j in (0,1)])

def paired(z,f,y,t,s,k):
    if not len(t):return dict(n=0)
    err=lambda v:abs(v[:,3:5].astype(float)-y[:,1:3])
    diff=err(z)-err(f)
    d=diff.mean(1)
    days=t//DAY
    def split(keys):
        return {str(key):[int(sumix.size),d[sumix].mean(),d[sumix].sum()/len(t),diff[sumix].mean(0).tolist()]
                for key in np.unique(keys) if (sumix:=np.flatnonzero(keys==key)).size}
    r=dict(new=core(z,y),fixed=core(f,y),delta=d.mean(),side=diff.mean(0).tolist(),
           relative=d.mean()/err(f).mean() if err(f).mean() else None,
           days=split(days),symbols=split(np.array(ALL)[s]),durations=split(np.array(H)[k]),
           equal=int((z==f).all(1).sum()))
    if len(r['days'])>=10:
        blocks=np.array(list(r['days'].values()),dtype=object)
        ids=np.random.default_rng(51).integers(len(blocks),size=(10000,len(blocks)))
        n=blocks[:,0].astype(float)
        est=(n*blocks[:,1].astype(float))[ids].sum(1)/n[ids].sum(1)
        r['ci']=np.percentile(est,[2.5,97.5]).tolist()
    return r

def cell(z,y,t,s,h,vol,cost,spread,slip,regime,B):
    assert np.isfinite(z).all() and np.isfinite(y).all() and (vol>0).all()
    assert len(np.unique(t*108+s))==len(t)
    tick=TICKS[s]
    fee=cost-spread-slip
    true=y[:,1:3].astype(float)
    pred=z[:,3:5].astype(float)
    move=(true[:,0]-true[:,1])/2
    costMiss=int((~np.isclose(-true.mean(1),cost,atol=1e-5,rtol=1e-5)).sum())
    ts=np.unique(t)
    days=t//DAY
    side=z[:,:3].argmax(1)
    order=np.lexsort((t,s))
    links=(np.diff(s[order])==0)&(np.diff(t[order])<h*60)
    out=dict(costMiss=costMiss,n=len(t),days=len(np.unique(days)),times=len(ts),adjacentOverlap=int(links.sum()),
        dayMax=int(np.unique(days,return_counts=True)[1].max()),classes=np.bincount(y[:,0].astype(int),minlength=3).tolist(),
        decisions=np.bincount(side,minlength=3).tolist(),loss=loss(z,y,B),floor=int((vol<=tick).sum()),
        costError=abs(-pred.mean(1)-cost).mean(),moveError=abs((pred[:,0]-pred[:,1])/2-move).mean(),
        target=np.percentile(true,[0,1,50,99,100]).tolist(),predicted=np.percentile(pred,[0,1,50,99,100]).tolist(),
        splitAvailable=int(np.isfinite(spread).sum()),negativeFee=int((fee< -1e-5).sum()),zero=int((true==0).sum()))
    groups={'symbol':s,'category':GROUP[s],'regime':regime,'vol':np.digitize(vol/tick,[2,10,50]),
            'cost':np.digitize(cost,[.1,.5,1,5])}
    for j,key in enumerate(('LONG','SHORT')):
        p,v=pred[:,j],true[:,j]
        e=p-v
        gross=move*(1-2*j)
        sign=np.sign(p)==np.sign(v)
        def summary(i):
            return dict(n=len(i),pred=p[i].mean(),actual=v[i].mean(),bias=e[i].mean(),mae=abs(e[i]).mean(),
                median=np.median(abs(e[i])),sign=sign[i].mean(),rho=rho(p[i],v[i]),grossRho=rho(p[i],gross[i]),
                movementRho=rho((pred[i,j]-pred[i,1-j])/2,gross[i]),days=len(np.unique(days[i])),times=len(np.unique(t[i]))) if len(i) else dict(n=0)
        row=out[key]=dict(all=summary(np.arange(len(p))),selected=summary(np.flatnonzero(side==2-2*j)))
        matrix=np.array([p,v,e,abs(e),sign,gross,spread,slip,fee,cost])
        total=max(abs(e).sum(),1e-30)
        for group,values in groups.items():
            items=row[group]={}
            for g in np.unique(values):
                i=np.flatnonzero(values==g)
                name=ALL[g] if group=='symbol' else str(g)
                items[name]=[len(i),*[r[np.isfinite(r)].mean() if np.isfinite(r).any() else None for r in matrix[:,i]],abs(e[i]).sum()/total]
                if group=='symbol':
                    sel=i[side[i]==2-2*j]
                    items[name].extend([rho(p[i],v[i]),rho(p[sel],v[sel])])
        row['equalSymbol']=[float(np.mean([x for x in col if x is not None])) if any(x is not None for x in col) else None for col in zip(*(v[1:11] for v in row['symbol'].values()))]
    return out

def historical(names,out):
    net,scale=b.restore()
    data,df,ctx,_=b.prepare(names,scaler=scale,diagnose=False,persist=False)
    df=df[(df.t>=INC)&(df.t<LIMIT)]
    assert len(np.unique(df.t*len(names)+df.s))==len(df)
    identity=digest(data[3].tobytes())
    assert np.isfinite(scale[0]).all() and (scale[1]>0).all()
    out.update(identity=identity,minStd=float(np.min(scale[1])),periods={},versions={},scale={})
    if names==NAMES:
        with np.load(b.OUT/'forecast.npz') as src:
            assert str(src['identity'])==identity
            z=src['corrected']
        states=load(b.OUT/'fit.json')['forecasts']
    else:
        z=np.empty((len(df),len(H),7),np.float32)
        states=read(b.OUT/'dated.pt')
    dated=load(OUT/'archive049.json')['dated']
    units=load(OUT/'cost048.json')
    for day,w in zip(range(INC,LIMIT,DAY),states,strict=True):
        ids=np.flatnonzero(df.day==day//DAY)
        if names==NAMES:assert digest(z[ids].tobytes())==w
        elif len(ids):
            net.load_state_dict(w)
            z[ids]=b.predict(net,data,df,ctx,ids)
            time.sleep(.04)
        counts=np.bincount(df.s[ids],minlength=len(names))
        assert all(counts[i]==dated.get(n,{}).get(str(day),0) for i,n in enumerate(names))
        out['versions'][day]=digest(z[ids].tobytes())
    y,due=prev.targets(data,df)
    s=np.array([ALL.index(n) for n in names])[df.s]
    for label,lo,hi in [('July',INC,CAL),('development',CAL,LIMIT)]:
        period=(df.t>=lo)&(df.t<hi)
        result=out['periods'][label]={}
        for j,n in enumerate(names):
            ix=np.flatnonzero(period&(df.s==j))
            r=data[1][n][df.i[ix]]
            assert units[n]['point']==units[n]['trade_tick_size']==CAT[n]['trade_tick_size']
            assert np.allclose(df.spread[ix]*df.vol[ix],r['spread']*units[n]['point'])
            out['scale'][label+n]=scalecheck(data[3][df.g[ix]])
            for k,h in enumerate(H):
                i=ix[due[ix,k]<hi]
                end=np.minimum(df.i[i]+h//5,len(data[1][n])-1)
                assert np.array_equal(data[1][n]['time'][end]+300,df.t[i]+h*60)
                clipped=end!=df.i[i]+h//5
                if clipped.any():
                    out.setdefault('incomplete',{})[label+n+'/'+str(h)]=int(clipped.sum())
                    due[i[clipped],k]=LIMIT+DAY
                    end=end[~clipped]
                    i=i[~clipped]
                move=(data[1][n]['close'][end]-df.price[i])/df.vol[i]
                recovered=(y[i,k,1].astype(float)-y[i,k,2])/2
                bad=~np.isclose(move,recovered,atol=1e-5,rtol=1e-5)
                if bad.any():
                    out.setdefault('precision',{})[label+n+'/'+str(h)]=[int(bad.sum()),float(abs(move-recovered).max())]
                assert np.array_equal((move-df.cost[i]).astype(np.float32),y[i,k,1])
                assert np.array_equal((-move-df.cost[i]).astype(np.float32),y[i,k,2])
        for k,h in enumerate(H):
            i=np.flatnonzero(period&(due[:,k]<hi))
            result[h]=cell(z[i,k],y[i,k],df.t[i],s[i],h,df.vol[i],df.cost[i],df.spread[i],df.slip[i],df.regime[i],True)
            result[h]['coverage']={n:[int(sum1),int(sum2)] for n,sum1,sum2 in zip(names,
                np.bincount(df.s[period],minlength=len(names)),np.bincount(df.s[i],minlength=len(names)))}
            print(label,h,len(i),flush=True)

def sealed(d,t,s):
    p=d/f'forecast-{t}.pt'
    assert sha(p)==s['files'][t]
    f=read(p)
    assert t<=f['issued']<t+300 and f['issued']<=s['saved']<a.END
    return f

def online(state,B,out,common):
    d=OUT if B else DIR
    anchor=read(OUT/'initialA.pt')
    if not B:net=a.model(anchor).eval()
    assert state['base']==sha(b.OUT/'candidate.pt' if B else a.FILE)
    rows=[]
    reasons=defaultdict(Counter)
    pairedAB=[]
    out.update(blocks={},scale={},coverage=reasons,excluded=state.get('excluded',{}))
    blocks=sorted(state['files'])
    out['gaps']=[(u,v) for u,v in zip(blocks,blocks[1:]) if v-u>300]
    by=defaultdict(list)
    for (t,n,k),o in state['ledger'].items():by[t].append((n,k,o))
    for t in blocks:
        f=sealed(d,t,state)
        out['blocks'][t]=[f['version'],state['files'][t]]
        pair=f['version']>0 if B else t>=anchor['saved'] and f['version']>anchor['version']
        if not B:
            x=a.inputs(f,anchor)
            if pair:
                with torch.no_grad():fixed=net(x).cpu().numpy()
        norm=f['x'] if B else x.cpu().numpy()
        for j,k,o in by.pop(t,[]):
            n=j if B else f['items'][j]['n']
            if n not in ALL:continue
            cnt=reasons[n+'/'+str(H[k])]
            if o['status']!='stable':
                cnt[o['status']]+=1
                continue
            item=f['items'][j]
            if not B and (not item['a'] or n not in NAMES):
                cnt['mask']+=1
                continue
            if o.get('conflict049') or item.get('changed') or o['observed']>state['saved']:
                cnt['conflict']+=1
                continue
            assert o['observed']>=t+H[k]*60
            i=item['i'] if B else j
            z=f['z'][i,k] if B else f['adaptive'][i,k]
            frozen=(f['frozen'][i,k] if B else fixed[i,k]) if pair else np.zeros(7)
            y=o['y']
            if not np.isfinite(frozen).all():raise ValueError('invalid reference')
            s=ALL.index(n)
            vol=item['vol']
            if B:
                spread=item.get('spread')
                if spread is None:
                    raw=float(f['x'][i,-1,8])
                    spread=round((raw*state['std'][8]+state['mu'][8])/TICKS[s])*TICKS[s] if abs(raw)<8 else np.nan
                    cnt['spreadMissing' if np.isnan(spread) else 'spreadUnscaled']+=1
            else:spread=float(f['x'][i,-1,8])
            tick=TICKS[s]
            slip=2*max(1,np.ceil(round(spread/tick)/2))*tick if np.isfinite(spread) else np.nan
            regime=item.get('context',(-1,))[0] if B else -1
            if not B:
                assert np.isclose(o['delta']/vol,(float(y[1])-y[2])/2,atol=1e-5,rtol=1e-5)
            cnt['included']+=1
            cnt['paired']+=int(pair)
            if k<2:
                key=t,n,k
                if not B:common[key]=(o['fp'],item,z,y)
                elif key in common:
                    fp,it,az,ay=common[key]
                    if fp==o['fp'] and it['prefix']==item['prefix'] and np.allclose(ay,y,atol=1e-5) and np.allclose(
                        [it[q] for q in ('close','cost','vol')],[item[q] for q in ('close','cost','vol')],atol=1e-10):
                        pairedAB.append((t,s,k,z,az,y))
            rows.append((t,s,k,z,frozen,y,pair,vol,item['cost']/vol,spread/vol,slip/vol,regime))
            if n not in out['scale']:out['scale'][n]=[0,0,0]
            vals=scalecheck(norm[i])
            out['scale'][n]=[u+v for u,v in zip(out['scale'][n],vals)]
    out['unlinked']=sum(map(len,by.values()))
    t,s,k,z,f,y,pair,vol,cost,spread,slip,regime=map(np.asarray,zip(*rows))
    out['paired']=paired(z[pair],f[pair],y[pair],t[pair],s[pair],k[pair])
    out['periods']={'live':{}}
    if pairedAB:
        tt,ss,kk,bz,az,yy=map(np.asarray,zip(*pairedAB))
        out['BminusA']=paired(bz,az,yy,tt,ss,kk)
    for j,h in enumerate(H if B else H[:2]):
        i=k==j
        for n in ALL if B else NAMES:reasons[n+'/'+str(h)]['included']+=0
        if not i.any():continue
        row=out['periods']['live'][h]=cell(z[i],y[i],t[i],s[i],h,vol[i],cost[i],spread[i],slip[i],regime[i],B)
        jx=i&pair
        row['paired']=paired(z[jx],f[jx],y[jx],t[jx],s[jx],k[jx])
    print('paired',B,out['paired']['new'],out['paired']['delta'],flush=True)

def gradients(s,B,out):
    d=OUT if B else DIR
    seq=len(s['batches'])-1
    batch=s['batches'][seq]
    rows=[]
    for t,j,k in batch:
        o=s['ledger'][t,j,k]
        if o['status']!='stable':continue
        f=sealed(d,t,s)
        item=f['items'][j]
        i=item['i'] if B else j
        rows.append((f['x'][i],f['c'][i] if B else 0,k,o['y'],B or item['a']))
    n=len(rows)
    if B:
        net,_=b.restore()
        net.load_state_dict(s['net'])
        bank=read(OUT/'memory.pt')['recall']
        for i in (np.arange(n//10)+seq*137)%len(bank[0]):
            rows.append(tuple(r[i] for r in bank)+(True,))
    else:
        net=a.model(s)
        bank=read(a.FILE)['blocks'][0]
        for j in range(n//10):
            i=12+(seq+j)%(len(bank['ids'])-12)
            rows.append((bank['x'][bank['ids'][i]],0,j%2,bank['y'][i,j%2],True))
    x,c,k,y,mask=map(np.asarray,zip(*rows))
    net.train()
    params=list((net.base if B else net).gru.parameters())
    if B:params+=list(net.context.parameters())
    z=net(torch.from_numpy(x).cuda(),torch.from_numpy(c).cuda()) if B else net(a.inputs({'x':x},s))
    z=z[torch.arange(len(k)),torch.as_tensor(k,dtype=torch.long)]
    y=torch.from_numpy(y).cuda()
    mask=torch.from_numpy(mask).cuda()
    ce=F.cross_entropy(z[:,:3],y[:,0].long(),reduction='none')
    reg=F.smooth_l1_loss(z[:,3:],y[:,1:],reduction='none')
    parts=[(ce*mask).sum()/mask.sum().clamp(min=1)]
    parts.extend([(reg[:,j]*mask).sum()/mask.sum().clamp(min=1)*(.5 if B else .25) for j in range(2)])
    parts.extend([reg[:,j].mean()*.25 for j in (2,3)])
    g=torch.stack([torch.cat([p.flatten() for p in torch.autograd.grad(v,params,retain_graph=True)]) for v in parts])
    total=g.sum(0)
    out.update(seq=seq,n=n,recall=len(rows)-n,mask=int(mask.sum()),values=[float(v.detach()) for v in parts],
               norms=g.norm(dim=1).tolist(),total=float(total.norm()),cos=F.cosine_similarity(g,total[None]).tolist())

def memoryB(s,out):
    x,c,k,y=read(OUT/'memory.pt')['audit']
    assert len(k)==8192
    net,_=b.restore()
    for name in ('B0','B'):
        if name=='B':net.load_state_dict(s['net'])
        z=infer(net,x,c)[np.arange(len(k)),k]
        rows=out[name]={}
        for h,mask in [('all',k>=0)]+[(str(h),k==j) for j,h in enumerate(H)]:
            rows[h]=metrics(z[mask],y[mask])
            for cls in range(3):
                i=mask&(y[:,0]==cls)
                if i.any():rows[h+'/class/'+str(cls)]=metrics(z[i],y[i])
    out['previous']=load(OUT/'archive049.json')['B']

def monitor():
    r=load(OUT/'audit048.json')
    result={k:r[k] for k in ('at','bands','referenceBands','simulation','memory')}
    groups={}
    for h,table in r['bands']['bands'].items():
        for key,v in table.items():
            side=int(key)//10
            cnt=groups.setdefault(h+'/'+prev.NAMES[side],Counter())
            if not v['n']:continue
            cnt.update(populated=1,n=v['n'],sufficient=int(not any(v['missing'])),qualified=int(v['qualified']),
                       fewDays=int(v['days']<10),fewCases=int(v['n']<100),lower=int((v['lower'] or 0)<=0),
                       halves=int(min(v['halves'])<=0),vote=int(side!=v['vote']),maxdays=0)
            cnt['maxdays']=max(cnt['maxdays'],v['days'])
    result['detail']=groups
    return result

def main():
    A,B,r=start()
    common={}
    def work(name,func):
        print(name,flush=True)
        try:
            r[name]={}
            func(r[name])
        except Exception as e:
            traceback.print_exc()
            r['errors'][name]=repr(e)
        gc.collect()
    for tag,state in [('B',B),('A',A)]:
        work('grad'+tag,lambda out:gradients(state,tag=='B',out))
    work('A',lambda out:online(A,False,out,common))
    work('B',lambda out:online(B,True,out,common))
    work('memoryB',lambda out:memoryB(B,out))
    work('memoryA',lambda out:out.update(memory(A,load(OUT/'archive049.json'))))
    for label,names in [('46',NAMES),('62',b.additional())]:
        work(label,lambda out:historical(names,out))
    r['monitorEnd']=monitor()
    r['after']=[status(d)[1] for d in (DIR,OUT)]
    assert all(sha(Path(p))==h for p,h in r['hashes'].items())
    data=json.dumps(r,default=lambda v:v.item(),allow_nan=False)
    with DEST.open('x') as f:f.write(data)
    print('done',r['errors'],sha(DEST))

if __name__=='__main__':
    main()
