"""EXP-039 frozen inference and shared tick replay."""
import csv
import gzip
import trl027_eval as ev
from trl034 import *


@torch.no_grad()
def finish(net,version,x,y,econ,ts,order,meta,identity):
    inputs=[]
    for n,(r,offset,vol,cost,ok,m1,v) in meta.items():
        t=r["time"]+300
        ii=np.flatnonzero((t>=INC)&(t<LIMIT)&(np.arange(len(r))>=11))
        if not len(ii): continue
        pred=np.concatenate([net(torch.from_numpy(x[offset+j[:,None]+np.arange(-11,1)]).cuda()).cpu().numpy()[:,1]
                             for j in np.array_split(ii,1+len(ii)//2048)])
        logits=pred[:,:3]
        prob=np.exp(logits-logits.max(1,keepdims=True))
        prob/=prob.sum(1,keepdims=True)
        side=prob.argmax(1)
        key=side*10+np.minimum(9,(prob.max(1)*10).astype(int))
        inputs.append((n,v,r,ii,t[ii],pred,prob,side,key,y[offset+ii,1],cost[ii],vol[ii]))
    print("inference",len(inputs),flush=True)
    file=OUT/(version+".csv.gz")
    with gzip.open(file.with_suffix(".tmp"),"wt",compresslevel=1,newline="") as f:
        writer=csv.writer(f)
        writer.writerow("symbol time raw decision reason short flat long calS calF calL predL predS predUp predDown targetL targetS up down range cost delta errorL errorS".split())
        diag,events=diagnose(inputs,CAL,LIMIT,{n:v[4] for n,v in meta.items()},
                            {n:v[5] for n,v in meta.items()},writer)
    file.with_suffix(".tmp").replace(file)
    diag["version"]=version
    dump(OUT/"after.json",diag)
    print(diag["trace"]["ALL"]["first"],flush=True)
    info=json.loads((OUT/"progress.json").read_bytes())
    for n,_,_,_,_,_,prob,*_ in inputs:
        if n not in diag["latest"]: continue
        t,d,why,cp=diag["latest"][n]
        s,f,l=prob[-1]
        text=(f"STORICO SCADUTO | GRU {version} | epoca scelta {info['best_epoch']}/{info['epoch']} + giugno\r\n"
              f"Campioni fit + nuovi {len(order['fit'])+len(order['increment'])} | simboli A {len(inputs)}\r\n"
              f"M5 {datetime.fromtimestamp(t,timezone.utc):%Y-%m-%d %H:%M} | aggiornato {datetime.now():%Y-%m-%d %H:%M} locale\r\n"
              f"LONG {l:.3f} SHORT {s:.3f} FLAT {f:.3f}\r\n"
              f"Decisione storica {('SHORT','FLAT','LONG')[d+1]} | {why}\r\nValidazione indipendente assente")
        save(TERMINAL/"MQL5/Files"/("TRL034_"+n+".txt"),text.encode("ascii"))
    replay(events,inputs,version)


def replay(events,inputs,version):
    cat={a[0]:a[1] for a in inputs}
    bars={a[0]:a[2] for a in inputs}
    m=connect()
    quotes=Quotes(m)
    manifest=OUT/f"{version}-ticks.json"
    hashes=json.loads(manifest.read_bytes()) if manifest.exists() else {}
    old=ev.OCT
    ev.OCT=LIMIT
    cases={}
    try:
        for mode in ("fixed","trailing","benchmark"):
            for stress in (0,1):
                tag=mode+str(stress)
                path=OUT/f"{version}-{tag}.json"
                if not path.exists():
                    print(tag,flush=True)
                    result=simulate(events,cat,bars,quotes,mode=="benchmark",bool(stress),mode=="trailing")
                    assert len(result["book"])==sum(c["entries"] for c in result["counters"].values())
                    if any(hashes.get(k,h)!=h for k,h in quotes.hashes.items()):
                        raise RuntimeError("Tick revision between scenarios")
                    hashes.update(quotes.hashes)
                    dump(manifest,hashes)
                    dump(path,result)
                    print(result["stats"],flush=True)
                cases[tag]=json.loads(path.read_bytes())
        print({k:gate(cases[k+"0"],cases[k+"1"],cases["benchmark0"],cases["benchmark1"]) for k in ("fixed","trailing")})
    finally:
        ev.OCT=old
        quotes.close()
        m.shutdown()
