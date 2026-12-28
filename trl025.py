"""EXP-026. Offline consumer of MT5 tick blocks; no broker actions."""
import hashlib
from collections import Counter
from datetime import datetime, timedelta, timezone

import numpy as np

from backtest import ForexTick, ForexCostModel, QuantityConstraints, execute_eurusd_ticks
from trl022 import DAY, H, metrics

# digits, units per volume step, leverage, slip points, USD commission per 100k units
SPEC = dict(XAUUSD=(2, 1, 20, 5, 3500), USTEC=(2, .1, 20, 50, 0),
            US500=(2, .1, 20, 15, 0), GBPUSD=(5, 1000, 30, 3, 3.5),
            USDJPY=(3, 1000, 30, 3, 3.5))


def setup(symbol, day, rows, *, policy=None):
    digits, step, leverage, slip, fee = SPEC[symbol]
    jpy = symbol == "USDJPY"
    scale = 10**digits
    offset = 2 if policy else 0
    x = rows["time_msc"] - int(day)*DAY - offset*H
    i, j, k = np.searchsorted(x, [12*H, 16*H, 17*H])
    if i == j or j == len(x) or x[j] > 16*H+60000:
        return "coverage"
    pre = x[i:j]
    if (len(np.unique(pre//60000)) != 240 or np.max(np.diff(x[i:j+1])) > 60000
            or np.any(rows["bid"][i:j] > rows["ask"][i:j])):
        return "history"
    times, idx = np.unique(x[i:], return_index=True)
    b = np.minimum.reduceat(rows["bid"][i:], idx)
    a = np.maximum.reduceat(rows["ask"][i:], idx)
    edges = np.searchsorted(times, np.arange(12, 17)*H)
    n = edges[-1]
    prices = np.rint(b[:n]*scale).astype(np.int64)
    ranges = np.maximum.reduceat(prices, edges[:-1])-np.minimum.reduceat(prices, edges[:-1])
    move = int(prices[-1]-prices[0])
    distance = (int(sum(ranges))+3)//4
    if policy:
        distance = (int(sum(ranges))+7)//8
        move = policy(prices, edges, distance)
    if not distance or not move or (not policy and abs(move) < distance):
        return "flat"
    close = int(prices[-1])
    bid, ask = round(b[n]*scale), round(a[n]*scale)
    if (ask-bid)*10 > distance or bid <= close-distance or ask >= close+distance:
        return "spread_or_stop"
    worst = max(ask-close, close-bid)+distance+4*slip
    unit_risk = worst/(close-distance-2*slip if jpy else scale)+4*fee/100000
    cap = 10000 if jpy else 10000*scale/(ask+2*slip)
    quantity = round(int(min(10/unit_risk, cap)/step)*step, 8)
    if not quantity:
        return "size"
    if k == len(x):
        raise ValueError("unobserved exit")
    last = np.searchsorted(times, 17*H)+1
    if np.any(rows["bid"][j:np.searchsorted(x,x[k],side="right")] >
              rows["ask"][j:np.searchsorted(x,x[k],side="right")]) or np.max(np.diff(times[n:last])) > 60000:
        raise ValueError("invalid path")
    boundary = datetime.fromtimestamp(int(day)*86400, timezone.utc)+timedelta(hours=16+offset)
    ticks = [ForexTick.from_mt5(boundary+timedelta(milliseconds=int(t)-16*H), u, v,
                                digits=digits, continuous=True)
             for t,u,v in zip(times[n:last], b[n:last], a[n:last])]
    return boundary, ticks, quantity, close, distance, (move if policy else (1 if move > 0 else -1))


def record(symbol, prepared, book, follow, stress):
    at, ticks, q, close, distance, trend = prepared
    digits, step, leverage, slip, fee = SPEC[symbol]
    scale = 10**digits
    jpy = symbol == "USDJPY"
    sign = trend if follow else -trend
    mult = 2 if stress else 1
    capital = 10000+sum(v["net"] for v in book)
    trade = execute_eurusd_ticks(
        ticks, signal_close=at, exit_close=at+timedelta(hours=1),
        side="BUY" if sign == 1 else "SELL", quantity=q, stop=(close-sign*distance)/scale,
        costs=ForexCostModel(0, slip*mult, fee*mult, 1/scale),
        rules=QuantityConstraints(step, step), tick_size=1/scale, min_stop_ticks=0,
        max_gap=timedelta(seconds=60), equity_usd=capital, leverage=leverage,
        rollovers=(), zero_spread_confirmed=True, usd_base=jpy)
    end = datetime.fromisoformat(trade.exit.fill_session)
    quotes = np.array([(t.bid,t.ask) for t in ticks if t.at <= end])
    marks = quotes[:,0 if sign==1 else 1]
    start = ticks[0].ask if sign == 1 else ticks[0].bid
    pnl = q*(sign*(marks-start)-slip*mult/scale)
    final = pnl[-1]-q*slip*mult/scale
    if jpy:
        pnl /= np.where(pnl>0, quotes[:,1], quotes[:,0])
        final /= quotes[-1,1 if final>0 else 0]
    commission = q*fee*mult/100000
    if abs(final-2*commission-trade.net_pnl)>1e-8:
        raise ValueError("accounting mismatch")
    curve = capital+np.append(pnl-commission,trade.net_pnl)
    peak = np.maximum.accumulate(np.maximum(curve,book[-1]["peak"] if book else 10000))
    book.append(dict(day=str(at.date()),side=trade.entry.side,quantity=q,trend=follow,
                     net=trade.net_pnl,gross=trade.gross_pnl,costs=trade.total_costs,
                     peak=float(peak[-1]),dd=float(max(1-curve/peak)),
                     seconds=(end-ticks[0].at).total_seconds(),stop=trade.exit.reason=="tick_stop"))


def replay(symbol, blocks, manifest):
    books = {k: [] for k in ("adaptive","follow","adaptive_stress","follow_stress")}
    skipped = Counter()
    for month, chunks in blocks:
        digest = hashlib.sha256()
        for rows in chunks:
            digest.update(rows.tobytes())
            days = rows["time_msc"]//DAY
            for day in np.unique(days):
                lo,hi = np.searchsorted(days,[day,day+1])
                sample = setup(symbol,day,rows[lo:hi])
                if isinstance(sample,str):
                    skipped[sample]+=1
                    continue
                for key,book in books.items():
                    record(symbol,sample,book,key.startswith("follow"),key.endswith("stress"))
        if digest.hexdigest()!=manifest[str(month)][-1]:
            raise ValueError("changed input")
    stats = {k:metrics(v) for k,v in books.items()}
    def gate(suffix):
        v = stats["adaptive"+suffix]
        return (v["n"]>=30 and v["net"]>0 and (v["pf"] is None or v["pf"]>1)
                and v["dd"]<.02 and v["net"]>stats["follow"+suffix]["net"])
    return dict(books=books,stats=stats,skipped=skipped,passed=gate("") and gate("_stress"))
