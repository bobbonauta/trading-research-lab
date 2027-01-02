"""EXP-050, single offline development audit. No broker or optimizer."""
import gc, json, hashlib, datetime, time
from pathlib import Path
import numpy as np
from scipy.stats import rankdata
import trl043 as old
from trl042 import DIR, OUT, a, b, prev, load, read, digest, torch, NAMES, CAT, INC, CAL, LIMIT, DAY, FIT, MON, Counter
import psutil

def sha(path):
    with path.open('rb') as f:
        return hashlib.file_digest(f,'sha256').hexdigest()

def snap(folder):
    for _ in range(3):
        for p in sorted(folder.glob('current*.pt'),key=lambda p:p.stat().st_mtime_ns,reverse=True):
            try:
                h=sha(p)
                s=read(p)
                if h==sha(p) and s['serial']%2==int(p.stem[-1]):
                    assert all(int(x['step'])==s['step'] for x in s['opt']['state'].values())
                    return s,h
            except (OSError,ValueError,EOFError,RuntimeError):
                continue
    raise ValueError('unstable checkpoint')

def status(folder):
    s,h=snap(folder)
    row={k:s.get(k) for k in ('serial','version','step','halt','last','saved','stale','updates')}
    row.update(hash=h,counts=dict(Counter(o['status'] for o in s['ledger'].values())),
               learned=sum(o['status']=='stable' and 'batch' in o for o in s['ledger'].values()),
               revisions=sum(o.get('revisions',0)+int(o['status']=='revoked') for o in s['ledger'].values()))
    print(folder,row,flush=True)
    return s,row

def start():
    psutil.Process().nice(psutil.BELOW_NORMAL_PRIORITY_CLASS)
    torch.set_num_threads(2)
    s,r=status(DIR)
    _,q=status(OUT)
    paths=[Path('trl0%d.py'%i) for i in range(38,44)]+[prev.STATE,a.FILE,OUT/'initialA.pt',OUT/'archive049.json',
        DIR/'pre-resume-20270102.pt',b.OUT/'candidate.pt',b.OUT/'forecast.npz',b.OUT/'fit.json',
        b.OUT/'main-coverage.json',b.OUT/'cross-coverage.json',b.ROOT/'catalog.json']
    hashes={str(p):sha(p) for p in paths}
    now=datetime.datetime.now().astimezone().isoformat()
    report=dict(at=now,inputs=hashes,before=[r,q])
    with open('EXPERIMENTS.md','a',encoding='utf8') as f:
        f.write('\n### EXP-050 | Preregistrazione locale '+now+'\n\n')
        f.write('Base 5f76772, ordine df7610f. Sei punti e criteri invariati. Una esecuzione offline con .venv/Scripts/python.exe -B -u trl045.py. Maggio 2026 A, 8192 chiavi simbolo/chiusura M5/orizzonte, seed 49. B corrected luglio per calibrazione, 1 agosto-15 settembre 2026 server per sviluppo, LONG 15m. Chiavi simbolo/M5/orizzonte, sigilli giornalieri e SHA-256. Float32 originale, aggregati float64, tolleranza assoluta 1e-10 sulle medie archiviate. Spearman con ranghi medi, percentile giornaliero 10000 repliche PCG64 seed 50, minimo 10 giorni. Copertura a denominatori EXP-049. Test finale chiuso.\n\n')
        for p,h in list(hashes.items())+[(name+' cp'+str(v['serial']),v['hash']) for name,v in zip('AB',[r,q])]:
            f.write('- `'+p.replace(chr(92),'/')+'` '+h+'\n')
    return s,report


def backlog(s):
    pre=read(DIR/'pre-resume-20270102.pt')
    ms=s['metrics'][len(pre['metrics']):]
    assert pre['batches']==s['batches'][:len(pre['batches'])]
    assert all(m['history']==m['n']//10 for m in ms)
    by={m['version']:m for m in ms}
    rows=[]
    for batch in s['batches'][len(pre['batches']):]:
        obs=[s['ledger'][j] for j in batch]
        ver={o['batch'] for o in obs}
        assert len(ver)==1
        m=by[ver.pop()]
        assert m['n']==len(batch)
        times=[j[0] for j in batch]
        observed=[o['observed'] for o in obs]
        rows.append(dict(m,first=min(times),last=max(times),consolidated=[min(observed),max(observed)],
            emissions=len(set(times)),prior=sum(j in pre['ledger'] for j in batch),
            split=sum(times.count(t)//10 for t in set(times)),revoked=sum(o['status']=='revoked' for o in obs)))
    return dict(pre=[pre['serial'],pre['version'],pre['step'],pre['saved']],rows=rows,
        revocations=len(s['anomalies'])-len(pre['anomalies']),replayed=len(ms)-len(rows),
        resets=sum(m['step']==36303 for m in ms),memory_range=[min(m['memory'] for m in ms),max(m['memory'] for m in ms)],
        previous_memory=pre['metrics'][-1]['memory'],baseline=s['baseline'])

def metrics(z,y):
    r=b.metrics(z,y)
    return {key:r[key] for key in ('count','brier','mae')}

def memory(s,archive):
    base=read(OUT/'initialA.pt')
    parent=prev.parent()
    _,bars,meta,x,y,t,valid=prev.prepare(parent)
    assert digest(x.tobytes())==archive['identity']
    rng=np.random.default_rng(49)
    strata=[]
    for n,r in bars.items():
        off=meta[n][0]
        ids=np.arange(off,off+len(r))
        ids=ids[valid[ids]&(t[ids]>=FIT+3600)&(t[ids]+3600<MON)]
        ids=ids[(t[ids]-t[ids-11]==3300)&(t[ids+12]-t[ids]==3600)]
        for k in (0,1):
            for cls in range(3):
                pool=rng.permutation(ids[y[ids,k,0]==cls])
                strata.extend((j,n,int(i),k) for j,i in enumerate(pool[:256]))
    strata.sort(key=lambda v:v[0])
    _,names,ids,k=map(np.asarray,zip(*strata[:8192]))
    keys=list(zip(names,t[ids].tolist(),k.tolist()))
    block=read(a.FILE)['blocks'][0]
    assert len(set(keys))==8192 and max(t[ids])<block['decision']
    result=dict(keys=digest(json.dumps(keys).encode()),recall_time=block['decision'],previous=archive['A'])
    for tag,state in [('A0',base),('A',s)]:
        assert all(np.array_equal(state[key],parent[key]) for key in ('mu','std'))
        net=a.model(state).eval()
        with torch.no_grad():
            z=net(torch.from_numpy(x[ids[:,None]+np.arange(-11,1)]).cuda()).cpu().numpy()
            small=net(a.inputs(block,state)[block['ids'][:12]]).cpu().numpy()
        pred=z[np.arange(len(k)),k]
        target=y[ids,k]
        row=result[tag]={}
        for h,mask in [('15',k==0),('60',k==1),('all',k>=0)]:
            row[h]=metrics(pred[mask],target[mask])
            if h!='all':
                j=int(h=='60')
                row['small'+h]=metrics(small[:,j],np.asarray(block['y'])[:12,j])
            for group,v in [('class',target[:,0].astype(int)),('symbol',names)]:
                for value in np.unique(v[mask]):
                    ix=mask&(v==value)
                    row[h+'/'+group+'/'+str(value)]=metrics(pred[ix],target[ix])
    return result

def replay(ref):
    state=read(b.OUT/'candidate.pt')
    assert state['schema']==b.schema() and state['version']==46
    data,df,ctx,_=b.prepare(scaler=(state['mu'],state['std']),diagnose=False,persist=False)
    df=df[df.t>=INC]
    with np.load(b.OUT/'forecast.npz') as src:
        identity=digest(data[3].tobytes())
        assert str(src['identity'])==identity
        z=src['corrected']
    seals=load(b.OUT/'fit.json')['forecasts']
    for d,sha256 in zip(range(INC,LIMIT,DAY),seals,strict=True):
        assert digest(z[df.day==d//DAY].tobytes())==sha256
    y,due=prev.targets(data,df)
    cats=[prev.ev.group(CAT[n]) for n in NAMES]
    stats=prev.calibration(df,15,z[:,0],y[:,0],due[:,0],[sorted(set(cats)).index(c) for c in cats])
    code=stats['status']
    ix=np.flatnonzero((df.t>=CAL)&(due[:,0]<LIMIT)&(stats['side']==2)&np.isin(code,[0,8,9]))
    t=df.t[ix]
    names=np.array(NAMES)[df.s[ix]]
    p=stats['expected'][ix]
    v=stats['observed'][ix]
    local=stats['estimate'][ix]
    cost=df.cost[ix]
    gross=v+cost
    assert len(set(zip(names,t)))==len(ix)==168 and np.all(local>0)
    assert np.array_equal(p,z[ix,0,3]) and np.array_equal(v,y[ix,0,1])
    assert np.array_equal(p>0,code[ix]!=8) and np.all(due[ix,0]==t+1200)
    assert np.allclose(cost,df.spread[ix]+df.slip[ix]+df.fee[ix])
    for i in ix:
        r=data[1][NAMES[df.s[i]]]
        j=df.i[i]
        assert r['time'][j]+300==df.t[i] and r['time'][j+3]-r['time'][j]==900
        assert np.isclose((r['close'][j+3]-r['close'][j])/df.vol[i]-df.cost[i],stats['observed'][i],atol=1e-6)
    values=np.column_stack([gross,v,cost,df.spread[ix],df.slip[ix],df.fee[ix]])
    groups={}
    for tag,mask in [('entered',np.ones(len(ix),bool)),('excluded',p<=0),('survived',p>0)]:
        row=old.distribution(values[mask])
        assert row['n']==ref[tag]['n']
        for field in row.keys()-{'n'}:
            np.testing.assert_allclose(row[field],ref[tag][field],rtol=0,atol=1e-10)
        groups[tag]=row
    pairs=[dict(symbol=n,t=int(t[j]),h=15,forecast=int(i),seal=seals[int((t[j]-INC)//DAY)],
                vol=float(df.vol[i]),local=float(local[j]),expected=float(p[j]),accepted=bool(p[j]>0),
                **dict(zip(('gross','observed','cost','spread','slip','fee'),map(float,values[j]))))
           for j,(n,i) in enumerate(zip(names,ix))]
    with (OUT/'pairs050.json').open('x') as f:json.dump(pairs,f)
    return dict(identity=identity,seals=len(seals),pairs=sha(OUT/'pairs050.json'),groups=groups),pairs

def analyze(pairs):
    def col(k):return np.array([r[k] for r in pairs])
    p,v,t,n,edge=map(col,['expected','observed','t','symbol','local'])
    days=t//DAY
    def rho(x,y):
        if not np.ptp(x) or not np.ptp(y):return None
        return float(np.corrcoef(rankdata(x),rankdata(y))[0,1])
    blocks=[np.where(days==d)[0] for d in np.unique(days)]
    out=dict(rho=rho(p,v),days=len(blocks),symbols=len(set(n)),times=len(set(t)),
             overlaps=sum(int(np.sum((n[:i]==n[i])&(abs(t[:i]-t[i])<900))) for i in range(len(n))),
             local_observed=rho(edge,v),local_expected=rho(edge,p))
    if len(blocks)>=10 and out['rho'] is not None:
        rng=np.random.default_rng(50)
        samples=[]
        for _ in range(10000):
            ix=np.concatenate([blocks[i] for i in rng.integers(len(blocks),size=len(blocks))])
            r=rho(p[ix],v[ix])
            if r is not None:samples.append(r)
        out['undefined']=10000-len(samples)
        if samples:out['ci']=np.percentile(samples,[2.5,97.5]).tolist()
    for tag,m in [('all',p==p),('pass',p>0),('fail',p<=0)]:
        row=out[tag]=dict(days=dict(Counter(map(str,days[m]))),symbols=dict(Counter(n[m])))
        for field,x in [('forecast',p),('actual',v),('error',p-v),('local',edge)]:
            row[field]=[float(np.mean(x[m])),float(np.median(x[m])),float(np.mean(x[m]>0))]
    return out

def coverage(archive):
    src=load(b.OUT/'main-coverage.json')
    src.update(load(b.OUT/'cross-coverage.json'))
    symbols=NAMES+b.additional()
    assert len(set(symbols))==108 and set(symbols)==set(archive['M1'])
    cache=Path('MT5-TRL/bases/ICMarketsEU-Demo')
    cutoff=(OUT/'archive049.json').stat().st_mtime
    result={}
    for n in symbols:
        prior=archive['M1'][n]
        info=load(b.OUT/f'{n}-minutes.json')
        files=[p for p in (cache/'ticks'/n).glob('2026??.tkc') if p.stem<='202609']
        hcc=cache/'history'/n/'2026.hcc'
        row=result[n]=dict(ticks=len(files),changed=sum(p.stat().st_mtime>cutoff for p in files),
            hcc=hcc.exists(),missing=sum(not w[4] for w in info['windows']))
        if n not in NAMES:
            fx=load(b.OUT/f'{n}-fx.json')
            assert not fx['reason'] and all(sym in NAMES for sym,_ in fx['profit_route']+fx['margin_route'])
            with np.load(b.OUT/f'{n}-fx.npz') as f:
                if 'M1' in f:row['fx_minutes']=len(f['M1'])
        row['increments']=[str(p) for p in b.ROOT.glob(n+'-M1-*.npy') if int(p.stem.split('-')[-1])<LIMIT and p.stat().st_mtime>cutoff]
        for tag in ('fit','replay'):
            total,original,current=prior[tag]
            assert total==src[n][tag]['n'] and original==src[n][tag]['M1'] and not prior['added']
            row[tag]=[total,current,current]
    for group in (NAMES,b.additional(),symbols):
        print(len(group),[np.sum([result[n][k] for n in group],0) for k in ('fit','replay')])
    return result

def main():
    s,r=start()
    archive=load(OUT/'archive049.json')
    for name,fn in [('backlog',lambda:backlog(s)),('memory',lambda:memory(s,archive)),
                    ('replay',lambda:replay(archive['replayFilters']['15/LONG']['net'])),
                    ('coverage',lambda:coverage(archive))]:
        print(name,flush=True)
        try:
            value=fn()
            if name=='replay':
                r[name],pairs=value
                r['analysis']=analyze(pairs)
            else:r[name]=value
        except Exception as e:
            import traceback
            traceback.print_exc()
            r[name+'Error']=str(e)
        gc.collect()
    r['after']=[status(d)[1] for d in (DIR,OUT)]
    assert all(sha(Path(p))==h for p,h in r['inputs'].items())
    with (OUT/'audit050.json').open('x') as f:
        json.dump(r,f,default=lambda x:x.item(),allow_nan=False)

if __name__=='__main__':
    main()
