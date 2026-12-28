"""Read the single local checkpoint without writing a second report."""
from collections import defaultdict, Counter
import json, math
from statistics import mean
from trl028 import OUT, ROOT, MODES


def sign(values):
    sample=[v for v in values if abs(v)>1e-8]
    wins=sum(v>0 for v in sample)
    n=len(sample)
    return sum(math.comb(n,k) for k in range(wins,n+1))/2**n


def aggregate(rows):
    gain=sum(r["gain"] for r in rows)
    loss=sum(r["loss"] for r in rows)
    trades=sum(r["n"] for r in rows)
    net=sum(r["net"] for r in rows)
    wins=sum(r["wins"] for r in rows)
    return dict(folds=len(rows),trades=trades,wins=wins,positive=sum(r["net"]>0 for r in rows),
                mean_usd=round(net/len(rows),4),cost_avg=round(mean(r["cost"] for r in rows),4),
                pf=round(gain/loss,4) if loss else None,expectancy=net/trades if trades else None,
                worst_dd=max(r["dd"] for r in rows),gaps=sum(r["gaps"] for r in rows),
                worst=min((r["worst"] for r in rows if r["n"]),default=None),
                rejects=sum(sum(r["rejected"].values()) for r in rows))


def eligible(pairs):
    if len(pairs)<3:
        return False
    rows=[a for a,b in pairs]
    return (sum(a["net"]>0 for a in rows)>len(rows)/2 and
            sum(a["net"] for a in rows)>max(0,sum(b["net"] for a,b in pairs)) and
            sum(a["gain"] for a in rows)>sum(a["loss"] for a in rows) and
            all(a["n"]>=30 and a["dd"]<.02 and not a["gaps"] and not b["gaps"] for a,b in pairs))


def report(symbols,calendar=False):
    print("symbols",len(symbols),"bars",sum(v["rows"] for v in symbols.values()))
    print("tested",Counter(v["group"] for v in symbols.values() if v["folds"]))
    print("no folds",[n for n,v in symbols.items() if not v["folds"]])
    if calendar:
        print("recovered",sum(f["recovered"] for v in symbols.values() for f in v["folds"].values()))
    for mode in (("benchmark","033","034") if calendar else MODES):
        passed=set(symbols)
        for i in range(2):
            history=defaultdict(list)
            latest=[]
            for n,v in symbols.items():
                pairs=[]
                for year,f in v["folds"].items():
                    r=f[mode][i]
                    if year=="2026":
                        latest.append(r)
                    else:
                        pair=r,f["benchmark"][i]
                        history[year].append(pair)
                        pairs.append(pair)
                if not eligible(pairs):
                    passed.discard(n)
            if history:
                print(mode,i,aggregate([r for a in history.values() for r,b in a]))
            if latest:
                print("2026",mode,i,aggregate(latest))
            if i and mode!="benchmark":
                p=sign(mean(r["net"] for r,b in a) for a in history.values())
                q=sign(mean(r["net"]-b["net"] for r,b in a) for a in history.values())
                categories={symbols[n]["group"] for n in passed}
                print(mode,"passed",sorted(passed),"p",p,q,"candidate",
                      len(categories)>=2 and max(p,q)<=.025)


if __name__=="__main__":
    import sys
    calendar="--trl029" in sys.argv
    target=OUT.with_name("trl029.json") if calendar else OUT
    symbols=json.loads(target.read_bytes())["symbols"]
    cat=json.loads((ROOT/"catalog.json").read_bytes())
    if set(symbols)!={n for n,v in cat.items() if not v["reason"] and not v["usd_base"]}:
        raise SystemExit("Incomplete checkpoint")
    if calendar:
        original=json.loads(OUT.read_bytes())["symbols"]
        for n,v in symbols.items():
            if v["sha"]!=original[n]["sha"] or v["folds"].keys()!=original[n]["folds"].keys():
                raise SystemExit("Unmatched baseline "+n)
    report(symbols,calendar)
