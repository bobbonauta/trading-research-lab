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


def bands(df,h,stats,y,due,rows,day):
    side=stats['side']
    keys=10*side+np.minimum(9,(stats['p'].max(1)*10).astype(int))
    result={}
    for key in range(30):
        ix=np.flatnonzero((keys==key)&(due<day))
        dates=np.unique(due[ix]//DAY)
        daily=[float(stats['observed'][ix[due[ix]//DAY==d]].astype(float).mean()) for d in dates]
        n=len(ix)
        count=len(dates)
        low=float(np.mean(daily)-1.96*np.std(daily,ddof=1)/np.sqrt(count)) if count>1 else None
        split=int(sum(dates<day//DAY-15))
        halves=[sum(daily[:split]),sum(daily[split:])]
        classes=np.bincount(y[ix,0].astype(int),minlength=3).tolist()
        vote=int(np.argmax(classes)) if count else None
        sources=Counter(rows[i][2].get('source','048+') for i in ix)
        # Earliest possible D assuming every intervening day contributes and old dates survive.
        first=int(dates[0])*DAY if count else day
        earliest=max(day+max(0,10-count)*DAY,first+16*DAY)
        while earliest<=day+30*DAY:
            kept=dates[dates>=(earliest//DAY-30)]
            if len(kept)+(earliest-day)//DAY>=10:break
            earliest+=DAY
        result[key]=dict(n=n,days=count,sources=sources,classes=classes,vote=vote,
            first=min((rows[i][2]['observed'] for i in ix),default=None),
            last=max((rows[i][2]['observed'] for i in ix),default=None),
            lower=low,halves=halves,missing=[max(0,100-n),max(0,10-count)],calendar=earliest if h<1440 and key//10!=1 else None,
            qualified=bool(n>=100 and count>=10 and low>0 and min(halves)>0 and vote==key//10 and vote!=1))
    return result


def decisions(s,block,t,names):
    """One execution path. The second pass records only a counterfactual rejection code."""
    day=t//DAY*DAY
    items=block['items']
    cats=[prev.ev.group(CAT[n]) for n in names]
    groups=[sorted(set(cats)).index(c) for c in cats]
    histories=defaultdict(list)
    rejected=defaultdict(Counter)
    start=now()
    for (u,n,k),o in s['ledger'].items():
        reason=eligibility(u,k,o,day)
        if reason=='eligible':histories[k].append((u,n,o))
        else:rejected[H[k]][reason]+=1
    current=[(t,n,item) for n,item in items.items()]
    snapshot=dict(day=day,excluded=dict(rejected),bands={},control={})
    calibration=0.
    for field in ('decisions','control'):
        best={}
        for k,h in enumerate(H):
            rows=[r for r in histories[k] if field=='decisions' or 'source' not in r[2]]
            past=len(rows)
            rows.extend(current)
            df=np.rec.fromrecords([(u,u//DAY,names.index(n),*o['context']) for u,n,o in rows],
                    names='t,day,s,regime,thin,wide,m1')
            pred=np.stack([o['forecast'] if i<past else block['z'][o['i'],k] for i,(_,_,o) in enumerate(rows)])
            y=np.zeros((len(rows),5),np.float32)
            due=np.full(len(rows),day+DAY,dtype=np.int64)
            for i,(_,_,o) in enumerate(rows[:past]):
                y[i]=o['y']
                due[i]=int(o['observed'])
            flags=np.zeros((len(rows),10),bool)
            before=now()
            stats=prev.calibration(df,h,pred,y,due,groups,asof=day,audit=flags)
            calibration+=now()-before
            snapshot['bands' if field=='decisions' else field][h]=bands(df,h,stats,y,due,rows,day)
            left=prev.schedule(df[past:],names)
            for i,(u,n,item) in enumerate(current,past):
                code=int(stats['status'][i])
                if not code and left[i-past]<h*60:code=10
                def value(q):
                    v=stats[q][i]
                    return float(v) if np.isfinite(v) else None
                if field=='decisions':
                    failures=[prev.REASONS[j] for j in np.flatnonzero(flags[i])]
                    if not past:
                        failures.append('sample')
                        if stats['side'][i]==1:failures.append('flat')
                        if u%DAY+h*60>DAY-300:failures.append('rollover')
                        if stats['expected'][i]<=0:failures.append('net')
                        if (int(stats['side'][i])-1)*df.m1[i]<0:failures.append('M1')
                    if left[i-past]<h*60:failures.append('session')
                    item.setdefault('filters',[]).append(dict(flags=failures,group=value('category'),
                        expected=value('expected'),remaining=int(left[i-past]),lower=value('lower')))
                item.setdefault(field,[]).append([code,value('estimate')])
                if not code:
                    score=float(stats['score'][i])
                    if n not in best or score>best[n][1]:
                        if n in best:item[field][best[n][2]][0]=11
                        best[n]=(h,score,k,int(stats['side'][i])-1)
                    else:item[field][k][0]=11
        if field=='decisions':block['plans']=best
    snapshot['admissionChanges']=sum((d[0]==0)!=(c[0]==0) for v in items.values() for d,c in zip(v['decisions'],v['control']))
    snapshot['changes']=sum(d[0]!=c[0] for v in items.values() for d,c in zip(v['decisions'],v['control']))
    block['calibration049']=dict(day=day,changes=snapshot['changes'],admissionChanges=snapshot['admissionChanges'],
        sources=dict(sum((Counter(v['sources']) for table in snapshot['bands'].values() for v in table.values()),Counter())))
    s['bands049']=snapshot
    block['reasons']=dict(Counter(prev.REASONS[code] for v in items.values() for code,_ in v['decisions']))
    block['decision']=now()
    block['phases'].update(calibration=calibration,decision=block['decision']-start-calibration)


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
        if 'economic' in block:
            data=block['economic']
            why={n:((item['flags'] or ['pass'])[0],bins.get(str(item['key']),[None,None])[1])
                 for n,item in data['items'].items()}
            state['A'][t]=dict(counts=dict(Counter(v[0] for v in why.values())),why=why,
                plans=data['plans'],at=block['issued'],version=block['version'],phases=block['phases'])
            continue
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
        state['B'][t]=dict(counts=f['reasons'],version=f['version'],plans=f['plans'],at=f['decision'],phases=f.get('phases'))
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
    ref={t:v for t,v in state['A'].items() if 'plans' in v}
    days=state.setdefault('daysA',{})
    for t,v in sorted(ref.items()):
        d=t//DAY*DAY
        if v['plans'] and d not in days and now()>=d+DAY+60:
            days[d]=settle(worker,ref,d,m,days,reference=True)
    if any(t>=day and v['plans'] for t,v in ref.items()):
        state['intradayA']=settle(worker,ref,day,m,days,int(now())-1,reference=True)
    else:state.pop('intradayA',None)
    result=summary(state)
    result['reference']=summary(dict(A={},B=ref,days=days,intraday=state.get('intradayA')))
    return result


def settle(worker,entries,day,m,days,until=None,reference=False):
    events=defaultdict(dict)
    plans={}
    bars=defaultdict(list)
    catalog={}
    issued={}
    for t,entry in sorted(entries.items()):
        if t//DAY*DAY!=day:continue
        block=worker.acache[t][0]['economic'] if reference else worker.block(t)
        for n,item in block['items'].items():
            cat=catalog[n]=dict(CAT[n])
            if not reference and n not in NAMES:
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
        if state.get('intraday'):periods.append(state['intraday'])
        book=[v for d in periods for v in d[i]['book']]
        stats=prev.metrics(book)
        stats['dd']=max([0]+[d[i]['stats']['dd'] for d in periods])
        stats['winRate']=stats['wins']/len(book) if book else None
        stats['uncertain']=sum(v['uncertain'] for v in book)
        stats['execution']=dict(Counter(reason for d in periods for reason in d[i]['trace'].values()))
        profits=Counter()
        daily=Counter()
        for v in book:
            profits[v['symbol']]+=v['net']
            daily[v['day']]+=v['net']
        positive=[x for x in profits.values() if x>0]
        stats['concentration']=max(positive)/sum(positive) if positive else None
        returns=np.array(list(daily.values()))
        stats['sharpe']=float(returns.mean()/returns.std(ddof=1)) if len(returns)>1 and returns.std(ddof=1)>0 else None
        stats['open']=len((state.get('intraday') or {}).get(i,{}).get('active',{}))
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
    for tag in ('A','B'):
        for u,v in reversed(s['sim048'][tag].items()):
            if v.get('phases'):
                v['phases'].setdefault('maturation',times['Ainspect' if tag=='A' else 'inspect'])
                v['phases'].setdefault('compare',times['compare'])
                break
    report.update(bands=s.get('bands049'),frozen=load(OUT/'bins048.json'))
    last=worker.block(s['cursor'])
    report['decisions']={n:dict(context=v['context'],filters=v['filters'],native=v['decisions'],control=v['control'],
        bins=[int(p.argmax())*10+min(9,int(p.max()*10)) for p in a.probabilities(last['z'][v['i']])])
        for n,v in last['items'].items() if 'filters' in v}
    if (OUT/'archive049.json').exists():
        report['referenceBands']=load(OUT/'archive049.json').get('frozen')
    report['latency']=latency(s['sim048'])
    dump(OUT/'audit048.json',report)
    lines=['SIM INTERNA | NO ORDINI | campione insufficiente']
    for name in ('A','B'):
        v=sim[name]
        count=v['counts'].get('pass',0)
        levels=[r['alert'] for r in mem[name].values()]
        alert=max(levels,key=['OK','attention','anomaly','critical','over25'].index)
        last=max(live['files']) if name=='A' else s['cursor']
        lines.append(f"{name} M5 {stamp(last)} mem {alert} ammessi {count} respinti {v['total']-count} | "+
                     (f"60m, pos/chiuse {sim['reference']['base']['open']}/{sim['reference']['base']['n']}" if name=='A' else '7 orizzonti'))
    for tag in ('base','stress'):
        v=sim[tag]
        opened=v['open']
        lines.append(f"B {tag} piani oggi {v['pending']} aperte {opened} chiuse {v['n']} "+
                     (f"lordo {v['gross']:.2f} costi {v['costs']:.2f} netto {v['net']:.2f} PF {v['pf']} DD {v['dd']:.2%} E {v['avg']:.2f} {v['horizons']}"
                      if v['n'] else 'lordo/costi/netto/PF/DD/E/durate n/d'))
    if 'bands049' in s:
        rows=[v for bands in s['bands049']['bands'].values() for v in bands.values()]
        lines.append(f"B calib n {sum(v['n'] for v in rows)} gg max {max(v['days'] for v in rows)}/10 fasce idonee {sum(v['qualified'] for v in rows)}")
    save(a.TERMINAL/'MQL5/Files/TRL043.txt',('\r\n'.join(lines)+'\r\n').encode('ascii'))
    # The A process can publish after B on the same M5.
    current=(t,len(live['files']),len(s['files']),live['version'],s['version'])
    if 'bands049' in s and getattr(worker,'attribution_key',None)!=current:
        attribution(worker)
        worker.attribution_key=current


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

def archive049(cross_only=False):
    """Historical diagnostics only. No synthetic observed timestamp or change to sealed features."""
    from trl042 import MON,FIT
    from trl034 import clean
    from trl027 import align
    m=b.connect()
    source=load(b.OUT/'main-coverage.json')
    source.update(load(b.OUT/'cross-coverage.json'))
    previous=load(OUT/'archive049.json') if cross_only else {}
    coverage=previous.get('M1',{})
    census=previous.get('census',{})
    fx_bars={}
    try:
        for n in (b.additional() if cross_only else NAMES+b.additional()):
            original=n in NAMES
            if original:
                bars=b.archive(n,'M5')
            else:
                with np.load(b.OUT/f'{n}-fx.npz') as f:bars=f['M5']
            bars=clean(bars[bars['time']<LIMIT])
            t=bars['time']+300
            valid=(np.arange(len(t))>=11)&(t-np.roll(t,11)==3300)
            # Upper bound before FX validity on the additional universe.
            dates,counts=np.unique(t[valid&(t>=INC)&(t<LIMIT)]//DAY,return_counts=True)
            census[n]={int(d):int(c) for d,c in zip(dates,counts)}
            if not original:
                fx=load(b.OUT/f'{n}-fx.json')
                for symbol,_ in fx['profit_route']+fx['margin_route']:
                    if symbol not in fx_bars:
                        if symbol in NAMES:fx_bars[symbol]=clean(b.archive(symbol,'M5'))
                        else:
                            with np.load(b.OUT/f'{symbol}-fx.npz') as f:fx_bars[symbol]=f['M5']
                valid &= b.currency_context(n,dict(CAT[n]),fx_bars,t)
            minutes=b.minutes(n)
            if minutes is None:minutes=np.empty(0,bars.dtype)
            native=m.copy_rates_from_pos(n,m.TIMEFRAME_M1,1,m.terminal_info().maxbars-2)
            if native is None:raise ConnectionError(n)
            extra=native[(native['time']>=b.START)&(native['time']<LIMIT)&
                         ~np.isin(native['time'],minutes['time'])]
            info=load(b.OUT/f'{n}-minutes.json')
            p=CAT[n]['trade_tick_size']
            added=[extra]
            # Revisit windows where tick history was absent. Never replace existing minutes.
            for lo,hi,_,_,ticks,*_ in info['windows']:
                if ticks or not np.any(valid&(t>=lo+300)&(t<=hi)):continue
                q=m.copy_ticks_range(n,lo,hi-1,m.COPY_TICKS_ALL)
                if q is None or not len(q):continue
                r=b.bid_minutes(q,p,minutes.dtype)
                r=r[(r['time']>=lo)&(r['time']<hi)]
                if not len(r):continue
                g=r['time']//300*300
                idx=np.r_[0,np.flatnonzero(np.diff(g))+1]
                j=np.searchsorted(bars['time'],g[idx]).clip(max=len(t)-1)
                ok=g[idx]==bars['time'][j]
                for field,value in zip(b.FIELDS,(r['open'][idx],np.maximum.reduceat(r['high'],idx),
                        np.minimum.reduceat(r['low'],idx),r['close'][np.r_[idx[1:],len(r)]-1])):
                    ok &= abs(bars[field][j]-value)<.5*p
                if info['overlap'][0]>=10 and info['overlap'][1]>=.95*info['overlap'][0]:
                    added.append(r[np.repeat(ok,np.diff(np.r_[idx,len(r)]))])
            fresh=np.concatenate(added)
            fresh=fresh[~np.isin(fresh['time'],minutes['time'])]
            fresh=fresh[np.unique(fresh['time'],return_index=True)[1]]
            if len(fresh):
                path=OUT/f'{n}-delta049.npy'
                if not path.exists():
                    import io
                    buf=io.BytesIO()
                    np.save(buf,fresh)
                    save(path,buf.getvalue())
            after=np.sort(np.concatenate((minutes,fresh)),order='time') if len(fresh) else minutes
            mask=align(after,'M1',t,p,strict=True)[:,0]
            row=coverage[n]=dict(added=len(fresh),oldest=int(native['time'][0]))
            for tag,ix in [('fit',valid&(t<FIT)),('replay',valid&(t>=CAL)&(t<LIMIT))]:
                if int(ix.sum())!=source[n][tag]['n']:raise ValueError('M1 denominator '+n)
                row[tag]=[int(ix.sum()),source[n][tag]['M1'],int(mask[ix].sum())]
            print(n,row['fit'],len(fresh),flush=True)
    finally:m.shutdown()
    if cross_only:
        dump(OUT/'archive049.json',previous)
        return
    # Same May holdout as the parent monitor. Balance strata without reusing a target.
    data=prev.prepare(prev.parent())
    _,bars,meta,x,y,t,valid=data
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
    _,names,ids,k=zip(*strata[:8192])
    ids,k=np.array(ids),np.array(k)
    if len(set(zip(names,t[ids],k)))!=8192:raise ValueError('A audit keys')
    # Only aggregate results and the source identity leave this process.
    report=dict(at=now(),M1=coverage,census=census,horizons=list(H),symbols=Counter(names),
                identity=digest(x.tobytes()),A={},B={})
    from trl042 import latest,DIR
    for tag,state in [('A0',read(OUT/'initialA.pt')),('A',latest(DIR))]:
        net=a.model(state).eval()
        with torch.no_grad():
            z=net(torch.from_numpy(x[ids[:,None]+np.arange(-11,1)]).cuda()).cpu().numpy()
        report['A'][tag]={str(h):b.metrics(z[k==i,i],y[ids[k==i],i]) for i,h in enumerate(H[:2])}
        report['A'][tag]['all']=b.metrics(z[np.arange(len(k)),k],y[ids,k])
        report['A'][tag]['version']=state['version']
    del data,x,y,strata
    from trl042 import infer
    x,c,k,y=read(OUT/'memory.pt')['audit']
    for tag,state in [('B0',read(b.OUT/'candidate.pt')),('B',latest(OUT))]:
        net,_=b.restore()
        net.load_state_dict(state['net'])
        z=infer(net,x,c)[np.arange(len(k)),k]
        report['B'][tag]=b.metrics(z,y)
        report['B'][tag]['version']=state.get('version')
    dump(OUT/'archive049.json',report)
    print(report['B'],report['A']['A']['all'])


def reference_plans(block,rows,minutes,cat):
    """Run the actual EXP-044 policy on a closed prefix at issuance."""
    path=OUT/'bins048.json'
    if digest(path.read_bytes())!='17115c73da1d480c3a74284f7ee74b50c2912424d92b9b4900775c7ec4cba9f4':
        raise ValueError('Frozen calibration changed')
    table={int(k):v for k,v in load(path).items()}
    t=block['t']
    block['scheduled']=session_count(t,[n for n in cat if cat[n]['tier']=='A'])
    inputs=[]
    items={}
    flags={}
    def trace(n,i,reasons,side,decision,cp):
        flags[n]=[k for k,v in reasons.items() if v and k!='m1_missing']
        items[n]['missing']=bool(reasons['m1_missing'])
    for i,item in enumerate(block['items']):
        if not item['a']:continue
        n=item['n']
        r=rows[n]
        p=block['adaptive_p'][i:i+1,1]
        side=p.argmax(1)
        key=side*10+np.minimum(9,(p.max(1)*10).astype(int))
        inputs.append((n,cat[n],r,np.array([len(r)-1]),np.array([t]),block['adaptive'][i:i+1,1],
                       p,side,key,None,[item['cost']],[item['vol']]))
        items[n]=dict(close=item['close'],vol=item['vol'],cost=item['cost'],closes=r['close'][-12:].copy(),
                      spread=float(r['spread'][-1]*cat[n]['point']),key=int(key[0]),prefix=item['prefix'])
    events,_=prev.ev.decisions(inputs,table,t,t+1,minutes=minutes,trace=trace)
    plans={}
    for n,event in events[t].items():
        if event[0]:plans[n]=(60,0.,1,event[0])
        items[n]['flags']=flags[n]
    block['economic']=dict(items=items,plans=plans)


def sealed_history(worker):
    """One-time projection of original sealed inputs. Outcomes remain in the mutable ledger."""
    s=worker.s
    for t in s['files']:
        if t>=s['sim048']['start']:continue
        f=worker.block(t)
        if 'decision' in f:continue
        if f['base']!=s['base'] or not t<=f['issued']<t+300:raise ValueError('B lineage')
        original=None
        if t in worker.old['seals']:
            path=b.OUT/f'obs-{t}.pt'
            if digest(path.read_bytes())!=worker.old['seals'][t]:raise ValueError('original seal')
            original=read(path)
        seen=set()
        for n,item in f['items'].items():
            i=item['i']
            if i in seen:raise ValueError('duplicate index')
            seen.add(i)
            c=f['c'][i,-1]
            context=(int((c[0]+1)*2+c[1]),bool(c[6]),bool(c[7]),0)
            valid=not item.get('changed') and np.isfinite(c).all()
            if original:
                q=original['items'][n]
                fp=digest(f['x'][i].tobytes()+f['c'][i].tobytes()+np.array([q['price'],q['vol'],q['cost']]).tobytes())
                valid &= (original['model']==s['base'] and original['issued']==f['issued'] and
                          fp==q['fp'] and np.array_equal(q['z'],f['z'][i]) and q['vol']==item['vol']
                          and q['cost']*q['vol']==item['cost'] and q['price']==item['close'])
            for k in range(len(H)):
                o=s['ledger'][t,n,k]
                if not valid:
                    o['conflict049']=True
                    continue
                # M1 for past rows never enters the rolling estimates. No past signal is replayed.
                o.update(context=context,forecast=f['z'][i,k].copy(),source='046' if original else '047',
                         version049=f['version'])


def eligibility(t,k,o,day):
    if o['status']!='stable':return o['status']
    if o.get('conflict049') or 'context' not in o:return 'unproven'
    at=o['observed']
    if not t+60*H[k]+300<=o['first']<=at-60:return 'timing'
    if at<day-30*DAY:return 'expired'
    if at>=day:return 'later'
    if t%DAY+H[k]*60>DAY-300:return 'rollover'
    return 'eligible'


def session_count(t,names):
    df=np.rec.fromarrays([np.arange(len(names)),np.full(len(names),t)],names='s,t')
    return int(sum(prev.schedule(df,names)>0))


def latency(state):
    out={}
    for tag in ('A','B'):
        for cold in (True,False):
            data=defaultdict(list)
            lost=late=0
            for t,v in state[tag].items():
                phases=v.get('phases')
                if not phases or phases['cold']!=cold:continue
                for k,x in phases.items():
                    if k!='cold' and x is not None:data[k].append(x)
                data['total'].append(v['at']-t)
                late+=int(v['at']>t+60)
                for n,q in v.get('quotes',{}).items():
                    data['tick' if q[0]<=(t+60)*1000 else 'lateTick'].append(q[0]/1000-t)
                if v.get('checked'):
                    lost+=sum(n not in v['quotes'] or v['quotes'][n][0]>(t+60)*1000 for n in v['plans'])
            out[tag+('cold' if cold else 'warm')]=dict(late=late,lost=lost,
                measures={k:[len(x),*np.percentile(x,[50,95,100]).tolist()] for k,x in data.items()})
    return out


def distribution(rows):
    if not len(rows):return dict(n=0)
    x=np.array(rows,float)
    out=dict(n=len(x))
    if not x.shape[1]:return out
    for name,v in zip(('gross','net','cost','spread','slippage','commission'),x.T):
        out[name]=[float(v.mean()),*np.percentile(v,[5,50,95]).tolist(),float(np.mean(v>0))]
    return out


def attribution(worker=None):
    """Join original seals and latest ledgers by key. No reclassification of old decisions."""
    from trl042 import latest,DIR
    live,s=(worker.live,worker.s) if worker else (latest(DIR),latest(OUT))
    sim=s['sim048']
    groups=defaultdict(list)
    paths=defaultdict(list)
    paired={}
    filters=defaultdict(Counter)
    census=defaultdict(Counter)
    cut=now()
    bands=defaultdict(Counter)
    controls=Counter()
    for tag,state,folder in [('A',live,DIR),('B',s,OUT)]:
        for t,seal in sorted(state['files'].items()):
            if worker and tag=='A' and t in worker.acache:f=worker.acache[t][0]
            elif worker and tag=='B':f=worker.block(t)
            else:
                path=folder/f'forecast-{t}.pt'
                if digest(path.read_bytes())!=seal:raise ValueError('seal')
                f=read(path)
            row=sim[tag].get(t)
            era='049' if 'phases' in f else '048' if row else 'prior'
            if tag=='A':
                items={v['n']:(i,v) for i,v in enumerate(f['items']) if v['a']}
            else:items={n:(v['i'],v) for n,v in f['items'].items()}
            for n,(i,v) in items.items():
                p=CAT[n]['trade_tick_size']
                if tag=='A':spr=v['spr049'] if 'spr049' in v else f['x'][i,-1,8]
                else:
                    if 'spread' not in v and abs(f['x'][i,-1,8])>=8:raise ValueError('clipped spread')
                    spr=v.get('spread',f['x'][i,-1,8]*s['std'][8]+s['mu'][8])
                points=round(float(spr)/p)
                spread=points*p/v['vol']
                slip=2*max(1,np.ceil(points/2))*p/v['vol']
                cost=v['cost']/v['vol']
                fee=cost-spread-slip
                if fee< -1e-5:raise ValueError(('cost',n,fee))
                for k,h in enumerate(H[:2] if tag=='A' else H):
                    o=state['ledger'][t,i if tag=='A' else n,k]
                    z=f['adaptive' if tag=='A' else 'z'][i,k]
                    prob=a.probabilities(z)
                    side=int(prob.argmax())
                    key=10*side+min(9,int(prob.max()*10))
                    label=prev.NAMES[side]
                    census[f'{tag}/{t//DAY}/{n}/{h}'][o['status']]+=1
                    if tag=='B':
                        cause=eligibility(t,k,o,s['bands049']['day'])
                        bands[f'{h}/{key}'][cause]+=1
                        if cause=='eligible':
                            expiry=int(o['observed']//DAY+31)*DAY
                            if eligibility(t,k,o,expiry)!='expired':raise ValueError('expiry')
                    first=None
                    if row and (tag=='B' or h==60):
                        flags=[]
                        if tag=='A':
                            first=row['why'][n][0]
                            if 'economic' in f:flags=f['economic']['items'][n]['flags']
                        else:
                            first=prev.REASONS[v['decisions'][k][0]]
                            if 'filters' in v:
                                flags=v['filters'][k]['flags']
                                control=prev.REASONS[v['control'][k][0]]
                                controls[f'{control}/{first}']+=1
                        axis=f'{era}/{tag}/{h}/{label}'
                        filters[axis]['first '+first]+=1
                        for reason in set(flags):filters[axis]['also '+reason]+=1
                        if h==60:
                            paired.setdefault((t,n),{})[tag]=(era,first,v['prefix'],v['cost'],v['close'],
                                                             v['vol'],row.get('plans',{}).get(n,[0])[0])
                    if o['status']!='stable':continue
                    y=o['y']
                    values=[]
                    if side!=1:
                        net=float(y[1 if side==2 else 2])
                        values=[net+cost,net,cost,spread,slip,max(0,fee)]
                    for axis in ('all',n,prev.ev.group(CAT[n])):
                        groups[f'{tag}/{h}/{label}/{axis}'].append(values)
                    groups[f'{tag}/all/{label}'].append(values)
                    if first:paths[f'{era}/{tag}/{h}/{label}'].append((first,values))
    matches=defaultdict(Counter)
    for pair in paired.values():
        if len(pair)!=2:
            tag=next(iter(pair))
            matches[pair[tag][0]]['only'+tag]+=1
            continue
        x,y=pair['A'],pair['B']
        era=x[0] if x[0]==y[0] else 'mixed'
        if x[2]!=y[2] or not np.allclose(x[3:6],y[3:6],atol=1e-10):
            matches[era]['incompatible']+=1
        else:matches[era][f'{x[1]}/{y[1]}/B{y[6]}']+=1
    waterfall={}
    for axis,rows in paths.items():
        era,tag,_,_=axis.split('/')
        order=(['gap','neutral','uncalibrated','disagreement','no_lower','nonpositive','low_return','m1_opposite']
               if tag=='A' and era=='049' else ['flat','sample','discord','lower','review'] if tag=='A'
               else ['flat','rollover','sample','discord','lower','instability','local','net','M1','session','rank'])
        steps=waterfall[axis]={}
        for reason in order:
            failed=[v for first,v in rows if first==reason]
            remain=[(first,v) for first,v in rows if first!=reason]
            steps[reason]=dict(entered=distribution([v for _,v in rows]),excluded=distribution(failed),
                               survived=distribution([v for _,v in remain]))
            rows=remain
        if any(reason!='pass' for reason,_ in rows):raise ValueError(axis)
    result=dict(at=cut,census=census,paired=matches,filters=filters,control=controls,
                coverage=bands,waterfall=waterfall,signal={k:distribution(v) for k,v in groups.items()})
    dump(OUT/'signal049.json',result)
    return result

def replay049():
    """Reconcile the dated development universe, never insert simulated consolidation dates."""
    net,scale=b.restore()
    states=read(b.OUT/'dated.pt')
    hashes=load(b.OUT/'fit.json')['forecasts']
    report=load(OUT/'archive049.json')
    report['dated']={}
    for names in (NAMES,b.additional()):
        data,df,ctx,_=b.prepare(names,scaler=scale,diagnose=False,persist=False)
        df=df[(df.t>=INC)&(df.t<LIMIT)]
        if len(np.unique(df.t*len(names)+df.s))!=len(df):raise ValueError('duplicate historical key')
        verified=0
        for day,w,sha in zip(range(INC,LIMIT,DAY),states,hashes,strict=True):
            ids=np.flatnonzero(df.day==day//DAY)
            if len(ids):
                net.load_state_dict(w)
                z=b.predict(net,data,df,ctx,ids)
                if not np.isfinite(z).all():raise ValueError('nonfinite')
                if names==NAMES and digest(z.tobytes())==sha:verified+=1
                for j,count in zip(*np.unique(df.s[ids],return_counts=True)):
                    report['dated'].setdefault(names[j],{})[int(day)]=int(count)
        print('diagnostic only',len(names),len(df),verified,flush=True)
        if names==NAMES:report['hashDays']=verified
        del data,df,ctx
    # Characterize the immutable reference table, without updating it.
    data=prev.prepare(prev.parent())
    valid=data[-1]&(data[-2]>=INC)&(data[-2]<CAL)
    net=prev.model(prev.parent()).eval()
    ids=np.flatnonzero(valid)
    with torch.no_grad():
        logits=np.concatenate([net(torch.from_numpy(data[3][ids[j:j+2048,None]+np.arange(-11,1)]).cuda())[:,1].cpu().numpy()
                               for j in range(0,len(ids),2048)])
    p=a.probabilities(logits)
    keys=p.argmax(1)*10+np.minimum(9,(p.max(1)*10).astype(int))
    table=load(OUT/'bins048.json')
    t=data[-2]
    ids12=np.minimum(ids+12,len(t)-1)
    ok=(t[ids]+3600<CAL)&(t[ids12]==t[ids]+3600)
    for key,(freq,low,n) in table.items():
        ii=ids[ok&(keys==int(key))]
        truth=np.bincount(data[4][ii,1,0].astype(int),minlength=3)
        if len(ii)!=n or not np.allclose(truth/n,freq):raise ValueError('reference table mismatch')
        table[key]=dict(n=n,days=len(np.unique(t[ii]//DAY)),classes=truth.tolist(),vote=int(np.argmax(freq)),
                        lower=low,firstSignal=int(t[ii].min()),lastSignal=int(t[ii].max()),excluded=int(sum(~ok&(keys==int(key)))))
    report['frozen']=table
    dump(OUT/'archive049.json',report)
    print('frozen',len(table),sum(v['n'] for v in table.values()))

def historical_filters():
    """Decompose EXP-046 on mature paths only, retaining the original competition for rank."""
    _,scale=b.restore()
    data,df,ctx,_=b.prepare(scaler=scale,diagnose=False,persist=False)
    df=df[df.t>=INC]
    with np.load(b.OUT/'forecast.npz') as src:
        if str(src['identity'])!=digest(data[3].tobytes()):raise ValueError('features')
        z=src['corrected']
    for d,sha in zip(range(INC,LIMIT,DAY),load(b.OUT/'fit.json')['forecasts'],strict=True):
        if digest(z[df.day==d//DAY].tobytes())!=sha:raise ValueError('dated seal')
    y,due=prev.targets(data,df)
    cats=[prev.ev.group(CAT[n]) for n in NAMES]
    groups=[sorted(set(cats)).index(c) for c in cats]
    left=prev.schedule(df,NAMES)
    plans=load(b.OUT/'B-plans.json')
    history=load(OUT/'archive049.json')
    table=history['replayFilters']={}
    for k,h in enumerate(H):
        stats=prev.calibration(df,h,z[:,k],y[:,k],due[:,k],groups)
        code=stats['status']
        code[(code==0)&(left<h*60)]=10
        for i in np.flatnonzero((df.t>=CAL)&(code==0)):
            if plans.get(f'{df.t[i]}|{NAMES[df.s[i]]}',[0])[0]!=h:code[i]=11
        if sum((df.t>=CAL)&(code==0))!=sum(v[0]==h for v in plans.values()):raise ValueError('plans')
        net=stats['observed']
        values=np.column_stack([net+df.cost,net,df.cost,df.spread,df.slip,df.fee])
        for side in (0,2):
            ix=(df.t>=CAL)&(due[:,k]<LIMIT)&(stats['side']==side)
            steps=table[f'{h}/{prev.NAMES[side]}']={}
            before=distribution(values[ix])
            for j in (3,1,4,5,6,7,8,9,10,11):
                fail=ix&(code==j)
                ix &= ~fail
                after=distribution(values[ix]) if fail.any() else before
                steps[prev.REASONS[j]]=dict(entered=before,excluded=distribution(values[fail]),survived=after)
                before=after
    dump(OUT/'archive049.json',history)
    print('replay',len(table),len(plans))
