"""TRL-026 offline campaign, monthly digests checked against TRL-025."""
from collections import Counter
import hashlib
from math import comb
import numpy as np
from trl025 import setup, record, metrics, DAY


def signals(prices, edges, distance):
    bars = [prices[i:j] for i,j in zip(edges, edges[1:])]
    h,l = [max(x) for x in bars], [min(x) for x in bars]
    o,c = bars[-1][0],bars[-1][-1]
    width = h[-1]-l[-1]
    prior = sum(h[i]-l[i] for i in range(3))
    drift = bars[2][-1]-bars[0][0]
    directions = {}
    if 3*width > prior:
        if c > max(h[:3]):
            directions["027"] = 1
        elif c < min(l[:3]):
            directions["027"] = -1
    if c < o and 2*(h[-1]-o) > width:
        directions["028"] = -1
    elif c > o and 2*(o-l[-1]) > width:
        directions["028"] = 1
    if 3*width < prior and abs(drift) >= distance and drift:
        directions["029"] = 1 if drift > 0 else -1
    return directions


def evaluate(pair):
    stats = [metrics(b) for b in pair]
    stress = pair[1]
    n = sum(abs(t["net"])>1e-8 for t in stress)
    w = sum(t["net"]>1e-8 for t in stress)
    p = sum(comb(n,k) for k in range(w,n+1))/2**n
    monthly = Counter()
    for t in stress:
        monthly[t["day"][:7]] += t["net"]
    passed = (p <= .05/15 and sum(v>0 for v in monthly.values())>=2 and
              all(v["n"]>=30 and v["net"]>0 and (v["pf"] is None or v["pf"]>1)
                  and v["dd"]<.02 for v in stats))
    return dict(stats=stats, p=p, monthly=monthly, passed=passed, books=pair)


def campaign(symbol, blocks, manifest, ids=("027","028","029")):
    books = {k:[[],[]] for k in ids}
    skipped = Counter()
    for month,chunks in blocks:
        digest = hashlib.sha256()
        for rows in chunks:
            digest.update(rows.tobytes())
            days = rows["time_msc"]//DAY
            for day in np.unique(days):
                lo,hi = np.searchsorted(days,[day,day+1])
                try:
                    sample = setup(symbol,day,rows[lo:hi],policy=signals)
                except ValueError as e:
                    if str(e) not in ("invalid path","unobserved exit"):
                        raise
                    skipped["invalid:"+str(day)] += 1
                    continue
                if isinstance(sample,str):
                    skipped[sample]+=1
                    continue
                for key,direction in sample[-1].items():
                    if key in books:
                        for stress,book in enumerate(books[key]):
                            record(symbol,(*sample[:-1],direction),book,True,bool(stress))
        if digest.hexdigest()!=manifest[str(month)][-1]:
            raise ValueError("input changed")
    result={k:evaluate(v) for k,v in books.items()}
    if any(k.startswith("invalid:") for k in skipped):
        for v in result.values():
            v["passed"]=False
    return dict(skipped=skipped, results=result)
