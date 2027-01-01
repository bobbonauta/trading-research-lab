"""EXP-048. Read-only diagnostics and delayed internal settlement."""
from collections import Counter, defaultdict
import numpy as np
from trl042 import (a,b,prev,OUT,DAY,H,INC,CAL,LIMIT,NAMES,CAT,load,dump,
                    read,torch,now,stamp,digest,save)
from trl027_audit import gaps,sessions


def research():
    """Only dated outputs, no update or change of trading decisions."""
    m=b.connect()
    rows={}
    try:
        for n in NAMES+b.additional():
            v=m.symbol_info(n)
            r=rows[n]={k:getattr(v,k) for k in ('digits','point','trade_tick_size',
                         'trade_tick_value','currency_profit','trade_contract_size','spread')}
            if v.point!=v.trade_tick_size or v.trade_tick_size!=CAT[n]['trade_tick_size']:
                raise ValueError('review historical units '+n)
            if n in ('POLUSD','KSMUSD'):
                ticks=m.copy_ticks_range(n,CAL+2*DAY,CAL+3*DAY-1,m.COPY_TICKS_ALL)
                good=ticks[(ticks['ask']>=ticks['bid'])&(ticks['bid']>0)]
                r.update(ticks=len(good),tickSpread=np.percentile((good['ask']-good['bid'])/v.point,[50,99]).tolist(),
                         gaps60=int(sum(np.diff(good['time'])>60)))
    finally:m.shutdown()
    # Frozen July calibration EXP-044. Rebuild only the bins from the chronological parent.
    data=prev.prepare(prev.parent())
    valid=data[-1]&(data[-2]>=INC)&(data[-2]<CAL)
    net=prev.model(prev.parent()).eval()
    ids=np.flatnonzero(valid)
    with torch.no_grad():
        logits=np.concatenate([net(torch.from_numpy(data[3][ids[j:j+2048,None]+np.arange(-11,1)]).cuda())[:,1].cpu().numpy()
                               for j in range(0,len(ids),2048)])
    cursor=0
    inputs=[]
    masks={}
    for n,r in data[1].items():
        off,vol,cost,_=data[2][n]
        masks[n]=data[-1][off:off+len(r)]
        ii=np.flatnonzero(valid[off:off+len(r)])
        p=a.probabilities(logits[cursor:cursor+len(ii)])
        cursor+=len(ii)
        side=p.argmax(1)
        key=side*10+np.minimum(9,(p.max(1)*10).astype(int))
        inputs.append((n,None,r,ii,r['time'][ii]+300,None,p,side,key,data[4][off+ii,1],cost[ii],vol[ii]))
    table=prev.ev.calibrate(inputs,CAL,masks)
    if cursor!=len(logits) or len(table)!=18 or sum(t[2] for t in table.values())!=308345 or any(t[1] and t[1]>0 for t in table.values()):raise ValueError('A alignment')
    dump(OUT/'bins048.json',{str(k):v for k,v in table.items()})
    print('frozen bins',len(table),flush=True)
    del data,inputs,logits
    for names in (NAMES,b.additional()):
        study(names,rows)
        dump(OUT/'cost048.json',rows)
        print('audited',len(names),flush=True)


def study(names,rows):
    net,scale=b.restore()
    data,df,ctx,_=b.prepare(names,scaler=scale,diagnose=False)
    df=df[df.t>=INC]
    y,due=prev.targets(data,df)
    if names==NAMES:
        with np.load(b.OUT/'forecast.npz') as f:
            if str(f['identity'])!=digest(data[3].tobytes()):raise ValueError('B alignment')
            z=f['corrected']
        bins(df,y,due,z)
    else:
        z=np.empty_like(y,shape=(*y.shape[:2],7))
        for day,w in zip(range(INC,LIMIT,DAY),read(b.OUT/'dated.pt'),strict=True):
            ids=np.flatnonzero(df.day==day//DAY)
            if len(ids):
                net.load_state_dict(w)
                z[ids]=b.predict(net,data,df,ctx,ids)
    for i,n in enumerate(names):
        ix=np.flatnonzero((df.s==i)&(df.t>=CAL))
        if not len(ix):continue
        r=data[1][n][df.i[ix]]
        v=rows[n]
        if not np.allclose(df.spread[ix]*df.vol[ix],r['spread']*v['point']):raise ValueError(n)
        mask=due[ix]<LIMIT
        pred=z[ix][mask]
        target=y[ix][mask]
        if not len(pred):continue
        # Exact derivative of the individual EXP-046 objective w.r.t. seven outputs.
        p=a.probabilities(pred)
        truth=np.eye(3)[target[:,0].astype(int)]
        ce=-(truth*np.log(p.clip(1e-30))).sum(1)
        err=pred[:,3:]-target[:,1:]
        e=abs(err)
        weights=np.array([.5,.5,.25,.25])
        loss=ce+np.where(e<1,.5*e**2,e-.5)@weights
        g2=((p-truth)**2).sum(1)+((err.clip(-1,1)*weights)**2).sum(1)
        v.update(n=len(pred),mae=float(e[:,:2].mean()),loss=float(loss.sum()),grad2=float(g2.sum()),
                 zero=int(sum(r['high']==r['low'])),near=int(sum(r['high']-r['low']<=1.00001*v['point'])),
                 gaps=int(sum(np.diff(r['time'])>300)),rows=len(ix),stale=int(sum(r['tick_volume']==0)))
        for key,x in [('cost',df.cost[ix]),('vol',df.vol[ix]),('spr',r['spread']),('fee',df.fee[ix]),('slip',df.slip[ix])]:
            v[key]=np.percentile(x,[50,99]).tolist()
        v['costSum']=float(df.cost[ix].sum())


def bins(df,y,due,z):
    extreme=np.isin(df.s,[NAMES.index(n) for n in ('KSMUSD','POLUSD')])
    groups=[prev.ev.group(CAT[n]) for n in NAMES]
    ids=[sorted(set(groups)).index(k) for k in groups]
    book={}
    for k,h in enumerate(H):
        d=due[:,k]
        x=z[:,k]
        t=y[:,k]
        full=prev.calibration(df,h,x,t,d,ids)
        affected=prev.calibration(df,h,x,t,np.where(extreme,LIMIT+DAY,d),ids)
        side=full['side']
        key=10*side+np.minimum(9,(full['p'].max(1)*10).astype(int))
        valid=(df.t>=CAL)&(d<LIMIT)
        other=(df.t>=CAL)&~extreme&(side!=1)&np.isfinite(full['lower'])&np.isfinite(affected['lower'])
        delta=affected['lower'][other]-full['lower'][other]
        short=(df.t>=CAL)&(side==0)
        reasons=Counter(prev.REASONS[j] for j in full['status'][short])
        if reasons!=load(OUT/'filters046.json')[str(h)]['short']['first']:raise ValueError('SHORT')
        report=book[h]=dict(first=reasons,other=len(delta),changed=int(sum(abs(delta)>1e-7)),
                  positive=int(sum((full['lower'][other]<=0)&(affected['lower'][other]>0))),
                  meanShift=float(delta.mean()) if len(delta) else None,bins={})
        for j in np.unique(key[valid]):
            ok=valid&(key==j)
            low=full['lower'][ok]
            low=low[np.isfinite(low)]
            report['bins'][int(j)]=dict(n=int(ok.sum()),days=len(np.unique(df.day[ok])),
              classes=np.bincount(t[ok,0].astype(int),minlength=3).tolist(),
              categories=dict(Counter(groups[i] for i in df.s[ok])),high=int(sum(df.regime[ok]%2)),
              expected=float(full['expected'][ok].mean()),confidence=float(full['p'][ok].max(1).mean()),
              net=np.percentile(full['observed'][ok],[1,50,99]).tolist(),
              lower=np.percentile(low,[0,50,100]).tolist() if len(low) else None)
    dump(OUT/'sensitivity048.json',book)


def window(r,j,u,end,hours):
    """Fixed calendar deadline. Prefix and final M5 must be present."""
    if j<12 or not np.array_equal(r['time'][j-12:j],np.arange(u-3600,u,300)):
        return None,'prefix'
    right=np.searchsorted(r['time'],end)
    if right<=j or r['time'][right-1]!=end-300:
        return None,'deadline'
    span=r[j-12:right]
    if (np.diff(span['time'])<=0).any() or (span['time']%300).any():
        return None,'timestamps'
    if (span['spread']<0).any() or not ((span['low']>0)&(span['high']>=np.maximum(span['open'],span['close']))&
            (span['low']<=np.minimum(span['open'],span['close']))&np.isfinite(span['high'])).all():
        return None,'bad OHLC'
    if len(span)==12+(end-u)//300:return span,'continuous'
    missing=gaps(span['time'],hours)
    if missing.get('unresolved_inside',1):return None,'in-session/holiday'
    return span,'scheduled'


def warning(value):
    return next((name for limit,name in ((.05,'OK'),(.10,'attention'),(.15,'anomaly'),(.25000000001,'critical'))
                 if value<limit),'over25')


def maturity(s,t):
    totals={h:Counter() for h in H}
    for (u,n,k),o in s['ledger'].items():
        r=totals[H[k]]
        r['issued']+=1
        r['due']+=int(u+H[k]*60+300<=t)
        r[o['status']]+=1
        r['learned']+=int('batch' in o and o['status']=='stable')
        r['revisions']+=o.get('revisions',0)
        if 'cause' in o:r['why '+o['cause']]+=1
    return totals


def decisions(s,block,t,names):
    """Score only as-of completed labels. Reuse EXP-046 daily filters unchanged."""
    day=t//DAY*DAY
    items=block['items']
    ledger=s['ledger']
    cats=[prev.ev.group(CAT[n]) for n in names]
    groups=[sorted(set(cats)).index(c) for c in cats]
    best={}
    reasons=Counter()
    for k,h in enumerate(H):
        rows=[(u,n,o) for (u,n,j),o in ledger.items() if j==k and o['status']=='stable'
              and day-30*DAY<=o['observed']<day and 'context' in o]
        past=len(rows)
        rows.extend((t,n,item) for n,item in items.items())
        df=np.rec.fromrecords([(u,u//DAY,names.index(n),*o['context']) for u,n,o in rows],
                names='t,day,s,regime,thin,wide,m1')
        pred=np.stack([o['forecast'] if i<past else block['z'][o['i'],k] for i,(_,_,o) in enumerate(rows)])
        y=np.zeros((len(rows),5),np.float32)
        due=np.full(len(rows),day+DAY,dtype=np.int64)
        for i,(_,_,o) in enumerate(rows[:past]):
            y[i]=o['y']
            due[i]=int(o['observed'])
        stats=prev.calibration(df,h,pred,y,due,groups,asof=day)
        left=prev.schedule(df[past:],names)
        for i,(u,n,item) in enumerate(rows[past:],past):
            code=int(stats['status'][i])
            if not code and left[i-past]<h*60:code=10
            edge=stats['estimate'][i]
            item.setdefault('decisions',[]).append([code,float(edge) if np.isfinite(edge) else None])
            if not code:
                score=float(stats['score'][i])
                if n not in best or score>best[n][1]:
                    if n in best:item['decisions'][best[n][2]][0]=11
                    best[n]=(h,score,k,int(stats['side'][i])-1)
                else:item['decisions'][k][0]=11
    for item in items.values():
        reasons.update(prev.REASONS[code] for code,_ in item['decisions'])
    block.update(plans=best,reasons=dict(reasons),decision=now())


def audit_memory(worker,live):
    """Supplementary only. Never feed these verification targets to either optimizer."""
    result={}
    x,c,k,y=worker.bank['audit']
    from trl042 import infer
    for tag,net in [('B0',worker.fixed),('B',worker.net)]:
        z=infer(net,x,c)[np.arange(len(k)),k]
        result[tag]={h:b.metrics(z[k==i],y[k==i]) for i,h in enumerate(H)}
    root=read(a.FILE)['blocks'][0]
    ids=root['ids'][:12]
    for tag,net,state in [('A0',worker.ref,worker.anchor),('A',a.model(live).eval(),live)]:
        with torch.no_grad():z=net(a.inputs(root,state)[ids]).cpu().numpy()
        result[tag]={h:b.metrics(z[:,i],np.asarray(root['y'])[:12,i]) for i,h in enumerate(H[:2])}
    for name in ('A','B'):
        for h,row in result[name].items():
            base=result[name+'0'][h]
            row['alert']=warning(max(row[q]/base[q]-1 for q in ('brier','mae') if base[q]))
    return result


def monitor(worker,m,live,blocks):
    """Deferred accounting. Persist the sealed plan, settle whole intraday books once."""
    s=worker.s
    state=s['sim048']
    bins=load(OUT/'bins048.json')
    for t,(block,_) in blocks.items():
        if block['issued']<state['start']:continue
        if 'why' in state['A'].get(t,{}):continue
        counts=Counter()
        why={}
        for i,item in enumerate(block['items']):
            if not item['a']:continue
            p=block['adaptive_p'][i,1]
            side=int(p.argmax())
            key=str(10*side+min(9,int(10*p.max())))
            freq,low,_=bins.get(key,(None,None,0))
            reason=('flat' if side==1 else 'sample' if freq is None else 'discord' if np.argmax(freq)!=side
                    else 'lower' if low is None or low<=0 else 'review')
            why[item['n']]=(reason,low)
            counts[reason]+=1
        state['A'].setdefault(t,{}).update(counts=dict(counts),version=block['version'],why=why)
    for t in s['files']:
        if t+300<=state['start'] or t in state['B']:continue
        f=worker.block(t)
        if 'decision' not in f or f['decision']<state['start']:continue
        state['B'][t]=dict(counts=f['reasons'],version=f['version'],plans=f['plans'],at=f['decision'])
    # An observed diagnostic quote is never an execution.
    for model,entries in [('B',state['B']),('A',state['A'])]:
        for t in reversed(entries):
            if t<a.END and not entries[t].get('checked') and now()>t+60:
                block=worker.block(t) if model=='B' else blocks[t][0]
                at=entries[t].get('at',block['issued'])
                if now()<at+60:continue
                names=block['items'] if model=='B' else [v['n'] for v in block['items'] if v['a']]
                quotes={}
                for n in names:
                    ticks=m.copy_ticks_range(n,int(at),min(int(at)+61,a.END-1),m.COPY_TICKS_ALL)
                    if ticks is None:continue
                    rows=ticks[(ticks['time_msc']>at*1000)&(ticks['time_msc']<a.END*1000)&
                               (ticks['time_msc']<=(at+60)*1000)&(ticks['ask']>=ticks['bid'])&(ticks['bid']>0)]
                    if len(rows):
                        q=rows[0]
                        quotes[n]=(int(q['time_msc']),float(q['bid']),float(q['ask']))
                entries[t].update(checked=True,quotes=quotes)
    for t,row in sorted(state['B'].items()):
        day=t//DAY*DAY
        if not row['plans'] or day in state['days']:continue
        if now()<day+DAY+60:continue
        state['days'][day]=settle(worker,state['B'],day,m,state['days'])
    day=int(now()//DAY)*DAY
    if any(t>=day and v['plans'] for t,v in state['B'].items()):
        state['intraday']=settle(worker,state['B'],day,m,state['days'],int(now())-1)
    else:state.pop('intraday',None)
    return summary(state)


def settle(worker,entries,day,m,days,until=None):
    events=defaultdict(dict)
    plans={}
    bars=defaultdict(list)
    catalog={}
    issued={}
    for t,entry in sorted(entries.items()):
        if t//DAY*DAY!=day:continue
        block=worker.block(t)
        for n,item in block['items'].items():
            cat=catalog[n]=dict(CAT[n])
            if n not in NAMES:
                fx=load(b.OUT/f'{n}-fx.json')
                cat.update(fx=fx,usd_base=False,margin_ratio=fx['ratio'],
                           commission=3.5 if cat['path'].startswith('Forex') or 'Metals' in cat['path'] else 0)
            bars[n].extend(item['closes'])
            side=0
            if n in entry['plans']:
                h,score,_,side=entry['plans'][n]
                plans[t,n]=(h,score)
                issued[t,n]=entry['at']
            events[t][n]=(side,0,item['vol'],item['close'],True,item['cost'],None,item['spread'],len(bars[n])-1)
    bars={n:{'close':np.array(v)} for n,v in bars.items()}
    class Delayed(b.exchange_quotes()):
        def get(self,n,t,end):
            q=super().get(n,t,end)
            if until and q is not None:
                stop=np.searchsorted(q[0],until*1000)
                if not stop:return None
                q=tuple(v[:stop] for v in q)
            if q is None or (t,n) not in issued:return q
            j=np.searchsorted(q[0],issued[t,n]*1000,side='right')
            if j>=len(q[0]) or q[0][j]>(t+60)*1000:return None
            return tuple(v[j:] for v in q)
    out={}
    for stress in (0,1):
        history=[d[stress] for d in days.values()]
        cash=10000+sum(r['stats']['net'] for r in history)
        trace={}
        result=prev.ev.simulate(events,catalog,bars,Delayed(m),False,bool(stress),False,plans=plans,asof=until,
                                 trace=trace,cutoff=day+DAY,capital=cash,
                                 prior_peak=max([10000]+[r['peak'] for r in history]))
        out[stress]=dict(active=result.get('active',{}),book=result['book'],stats=result['stats'],trace=trace,peak=result['peak'])
    return out


def summary(state):
    result={}
    for name in ('A','B'):
        events=state[name]
        counts=Counter()
        for v in events.values():counts.update(v['counts'])
        result[name]=dict(counts=counts,total=sum(counts.values()),quotes=sum(len(v.get('quotes',{})) for v in events.values()))
    for i,name in enumerate(('base','stress')):
        periods=list(state['days'].values())
        if 'intraday' in state:periods.append(state['intraday'])
        book=[v for d in periods for v in d[i]['book']]
        stats=prev.metrics(book)
        stats['dd']=max([0]+[d[i]['stats']['dd'] for d in periods])
        stats['open']=len(state.get('intraday',{}).get(i,{}).get('active',{}))
        stats['pending']=sum(len(v['plans']) for t,v in state['B'].items() if t//DAY*DAY not in state['days'])
        stats['horizons']=dict(Counter(state['B'][v['entry']]['plans'][v['symbol']][0] for v in book))
        if abs(stats['gross']-stats['costs']-stats['net'])>1e-6:raise ArithmeticError('simulation')
        result[name]=stats
    return result


def contrasts(result):
    scores=result['scores']
    delta=result['delta']={}
    for left,right in [('A0','Anew'),('Bref','Bnew'),('pairedA','pairedB')]:
        for h in H:
            x,y=[scores.get(name+str(h),{}) for name in (left,right)]
            for d in ('0','1','7','30'):
                if d not in x or d not in y:continue
                out=delta[right+str(h)+'/'+d]={}
                if x[d]['count']!=y[d]['count']:raise ValueError('pair count')
                for k in ('brier','mae','balanced','ece'):
                    base=x[d][k]
                    diff=y[d][k]-base
                    out[k]=[diff,100*diff/base if base else None]
    result['unscoredCommon']=result['common']-sum(scores.get('pairedA'+str(h),{}).get('0',{}).get('count',0)
                                                     for h in H[:2])


def update(worker,m,t,times):
    s=worker.s
    live=worker.live
    sim=monitor(worker,m,live,worker.acache)
    key=(s['version'],live['version'])
    if getattr(worker,'memkey',None)!=key:
        worker.retention=audit_memory(worker,live)
        worker.memkey=key
    mem=worker.retention
    times.update(files=worker.reads,latency=s['cursor'] and worker.block(s['cursor'])['issued']-s['cursor'],
                 Aacquire=live.get('acquire'),Ainspect=live.get('inspect'))
    report=dict(at=now(),maturity=maturity(s,t),simulation=sim,memory=mem,timing=times,
                Astatus=Counter(o['status'] for o in live['ledger'].values()))
    dump(OUT/'audit048.json',report)
    lines=['SIM INTERNA | NO ORDINI | campione insufficiente']
    for name in ('A','B'):
        v=sim[name]
        count=v['counts'].get('pass',0)
        levels=[r['alert'] for r in mem[name].values()]
        alert=max(levels,key=['OK','attention','anomaly','critical','over25'].index)
        last=max(live['files']) if name=='A' else s['cursor']
        lines.append(f"{name} M5 {stamp(last)} mem {alert} ammessi {count} respinti {v['total']-count} | "+
                     ('60m, nessuna fascia positiva, aperte/chiuse 0/0, PnL n/d' if name=='A' else '7 orizzonti'))
    for tag in ('base','stress'):
        v=sim[tag]
        opened=v['open']
        lines.append(f"B {tag} piani oggi {v['pending']} aperte {opened} chiuse {v['n']} "+
                     (f"lordo {v['gross']:.2f} costi {v['costs']:.2f} netto {v['net']:.2f} PF {v['pf']} DD {v['dd']:.2%} E {v['avg']:.2f} {v['horizons']}"
                      if v['n'] else 'lordo/costi/netto/PF/DD/E/durate n/d'))
    save(a.TERMINAL/'MQL5/Files/TRL043.txt',('\r\n'.join(lines)+'\r\n').encode('ascii'))


def reconcile():
    """Replay only the archived EXP-046 plans through the incremental accounting path."""
    from trl027 import rolling,lag
    from types import SimpleNamespace
    archive=load(b.OUT/'B-plans.json')
    names=sorted({key.split('|')[1] for key in archive})
    data={}
    for n in names:
        r=b.archive(n,'M5')
        p=CAT[n]['trade_tick_size']
        vol=np.maximum(rolling(np.maximum(r['high']-r['low'],abs(r['close']-lag(r['close']))),12),p)
        data[n]=(r,vol)
    entries={}
    blocks={}
    for key,(h,score) in archive.items():
        t,n=key.split('|')
        t=int(t)
        entry=entries.setdefault(t,dict(plans={},at=t-.001))
        entry['plans'][n]=(h,score,H.index(h),1)
        items=blocks.setdefault(t,dict(items={}))['items']
        for symbol,(r,vol) in data.items():
            i=np.searchsorted(r['time'],t)-1
            if r['time'][i]!=t-300 or r['time'][i-11]!=t-3600:continue
            items[symbol]=dict(closes=r['close'][i-11:i+1],vol=vol[i],close=r['close'][i],
                               spread=r['spread'][i]*CAT[symbol]['trade_tick_size'],cost=None)
    worker=SimpleNamespace(block=blocks.__getitem__)
    m=b.connect()
    history={}
    try:
        for day in sorted({t//DAY*DAY for t in entries}):
            first=min(t for t in entries if t//DAY*DAY==day)
            pending=settle(worker,{t:v for t,v in entries.items() if t<=first},day,m,history,first+300)
            print('open',day,len(pending[0]['active']))
            history[day]=settle(worker,entries,day,m,history)
        for stress in (0,1):
            book=[p for d in history.values() for p in d[stress]['book']]
            original=load(b.OUT/f'B{stress}.json')['book']
            print('closed',stress,len(book),sum(p['net'] for p in book))
            if [(p['entry'],p['symbol']) for p in original]!=[(p['entry'],p['symbol']) for p in book]:
                raise ValueError('book keys')
            for k in ('net','gross','costs','exit','risk'):
                np.testing.assert_allclose([p[k] for p in book],[p[k] for p in original],rtol=0,atol=1e-7)
    finally:m.shutdown()
