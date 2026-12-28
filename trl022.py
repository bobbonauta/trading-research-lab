"""EXP-023 offline replay of input MT5 monthly arrays, no trading API."""
import hashlib
from datetime import datetime, timedelta, timezone
from math import isclose
from statistics import mean, stdev

import numpy as np

from backtest import ForexTick, ForexCostModel, QuantityConstraints, execute_eurusd_ticks

H = 3600000
DAY = 24 * H


def signal(closes):
    changes = np.diff(closes)
    move = int(closes[-1]) - int(closes[0])
    if not move:
        return None
    follow = 2 * abs(move) >= sum(abs(changes))
    return ("BUY" if move > 0 else "SELL"), bool(follow)


def compression025(high, low, close):
    """Nine completed M15 Bid bars, integer points."""
    ranges = high - low
    compressed = int(sum(ranges[4:8]))
    if not 0 < compressed < sum(ranges[:4]) or 4*ranges[8] <= compressed:
        return None
    if close > max(high[4:8]):
        side = "BUY"
    elif close < min(low[4:8]):
        side = "SELL"
    else:
        return None
    return side, max(50, (3*compressed+7)//8)


def prepare(day, r, *, filtered=False, breakout=False):
    # Nominal MT5 wall time encoded on a fixed axis, no UTC alignment claim.
    start = int(day) * DAY
    x = r["time_msc"] - start
    if np.any(np.diff(x) < 0):
        raise ValueError("reversed ticks")
    i, j, k = np.searchsorted(x, [8*H, 14*H, 15*H])
    if j == i or j == len(x) or x[j] > 14*H + 60000:
        return "coverage"
    pre = x[i:j]
    if (len(np.unique(pre // 60000)) != 360 or np.max(np.diff(pre)) > 60000
            or np.any(r["bid"][i:j] > r["ask"][i:j])):
        return "history"
    ends = np.searchsorted(x, np.arange(9, 15)*H) - 1
    if np.any(x[ends] == x[ends-1]):
        return "ambiguous_close"
    closes = np.rint(r["bid"][ends]*100000).astype(int)
    if breakout:
        edges = np.searchsorted(x, np.arange(47, 57)*(H//4))
        prices = np.rint(r["bid"][edges[0]:j]*100000).astype(int)
        starts = edges[:-1]-edges[0]
        decision = compression025(np.maximum.reduceat(prices, starts),
                                  np.minimum.reduceat(prices, starts), closes[-1])
    else:
        decision = signal(closes)
    if decision is None:
        return "flat"
    if k == len(x) or x[k] > 15*H + 60000:
        raise ValueError("missing exit")
    last = np.searchsorted(x, x[k], side="right")
    path = r[j:last]
    if np.any(path["bid"] > path["ask"]) or np.max(np.diff(path["time_msc"]), initial=0) > 60000:
        raise ValueError("invalid execution window")
    times, idx = np.unique(path["time_msc"], return_index=True)
    bids = np.minimum.reduceat(path["bid"], idx)
    asks = np.maximum.reduceat(path["ask"], idx)
    if round((asks[0]-bids[0])*100000) > (3 if breakout else 10):
        return "spread"
    boundary = datetime.fromtimestamp(start//1000, timezone.utc) + timedelta(hours=14)
    ticks = [ForexTick.from_mt5(boundary + timedelta(milliseconds=int(t)-start-14*H),
                               b, a, digits=5, continuous=True)
             for t, b, a in zip(times, bids, asks)]
    result = decision, int(closes[-1]), boundary, ticks
    return (*result, closes) if filtered else result


def exposure024(closes, tick):
    """Return EUR size and first reason for abstention, using only the entry quote."""
    side, efficient = signal(closes)
    rms = float(np.sqrt(np.mean(np.diff(closes)**2))) / 10
    spread = round((tick.ask - tick.bid)*100000)
    price = tick.ask if side == "BUY" else tick.bid
    distance = 20 + (round(price*100000) - int(closes[-1])) * (1 if side == "BUY" else -1) / 10
    units = min(5, int(100 / (max(distance, 2*rms) + 2.6)))
    reason = ("risk" if not units else "direction" if not efficient else
              "volatility" if rms < 4 else "entry_spread" if spread > 3 else None)
    return units*1000, reason


def replay(months, *, filtered=False, breakout=False):
    if filtered and breakout:
        raise ValueError("select only one protocol")
    books = {name: [] for name in ("adaptive", "follow", "adaptive_stress", "follow_stress")}
    skipped = {}
    digest = hashlib.sha256()
    previous = None
    for month, rows in months:
        if previous is not None and month != previous + 1:
            raise ValueError("noncontiguous months")
        previous = month
        digest.update(hashlib.sha256(rows.tobytes()).digest())
        days = rows["time_msc"] // DAY
        if not len(days) or np.any(np.diff(days) < 0):
            raise ValueError("missing or reversed data")
        for day in np.unique(days):
            lo, hi = np.searchsorted(days, [day, day+1])
            sample = prepare(day, rows[lo:hi], filtered=filtered, breakout=breakout)
            if isinstance(sample, str):
                skipped[sample] = skipped.get(sample, 0) + 1
                continue
            (trend, follow), close, at, ticks = sample[:4]
            quantity, reason = exposure024(sample[4], ticks[0]) if filtered else (1000, None)
            distance = 200
            if breakout:
                distance, follow = follow, True
                sign = 1 if trend == "BUY" else -1
                price = ticks[0].ask if sign == 1 else ticks[0].bid
                risk = distance + sign*(round(price*100000)-close)
                quantity = 1000*min(5, 1000//(max(distance, risk)+26))
                if not quantity:
                    reason = "risk"
            if reason:
                skipped[reason] = skipped.get(reason, 0) + 1
            for name, book in books.items():
                if not quantity or (reason and name.startswith("adaptive")):
                    continue
                side = trend if filtered or follow or name.startswith("follow") else ("SELL" if trend == "BUY" else "BUY")
                sign = 1 if side == "BUY" else -1
                stop = (close - sign*distance)/100000
                mark = ticks[0].bid if sign == 1 else ticks[0].ask
                if sign*(mark-stop) <= 0:
                    key = name + "_entry_already_stopped"
                    skipped[key] = skipped.get(key, 0) + 1
                    continue
                mult = 2 if name.endswith("stress") else 1
                capital = 10000 + sum(v["net"] for v in book)
                trade = execute_eurusd_ticks(
                    ticks, signal_close=at, exit_close=at+timedelta(hours=1),
                    side=side, quantity=quantity, stop=stop, costs=ForexCostModel(0, .3*mult, 3.5*mult),
                    rules=QuantityConstraints(1000, 1000, 20000000), tick_size=.00001,
                    min_stop_ticks=0, max_gap=timedelta(seconds=60), equity_usd=capital,
                    leverage=30, rollovers=(), zero_spread_confirmed=True,
                    trailing_ticks=distance if breakout and name.startswith("adaptive") else None)
                entry, exit_ = trade.entry, trade.exit
                end = datetime.fromisoformat(exit_.fill_session)
                marks = np.array([t.bid if sign == 1 else t.ask for t in ticks if t.at <= end])
                expected = quantity*(sign*(marks[-1]-entry.fill_price)-.00003*mult-.00007*mult)
                if not isclose(expected, trade.net_pnl, abs_tol=1e-8):
                    raise ValueError("accounting mismatch")
                curve = capital - entry.commission + sign*quantity*(marks-entry.fill_price)
                curve = np.append(curve, capital+trade.net_pnl)
                peak = np.maximum.accumulate(np.maximum(curve, book[-1]["peak"] if book else 10000))
                book.append(dict(day=str(at.date()), side=side, trend=follow, net=trade.net_pnl,
                                 costs=trade.total_costs, gross=trade.gross_pnl, peak=float(peak[-1]),
                                 dd=float(max(1-curve/peak)), seconds=(end-ticks[0].at).total_seconds(),
                                 stop=exit_.reason == "tick_stop"))
                if filtered or breakout:
                    book[-1]["quantity"] = quantity
                if breakout:
                    book[-1]["distance_points"] = distance
    return dict(digest=digest.hexdigest(), skipped=skipped, books=books)


def metrics(book):
    pnl = [v["net"] for v in book]
    wins = sum(x for x in pnl if x > 0)
    losses = -sum(x for x in pnl if x < 0)
    return dict(n=len(book), net=sum(pnl), pf=wins/losses if losses else None,
                gross=sum(v["gross"] for v in book), costs=sum(v["costs"] for v in book),
                dd=max((v["dd"] for v in book), default=0), wins=sum(x>0 for x in pnl),
                worst=min(pnl, default=None), avg=mean(pnl) if pnl else None,
                std=stdev(pnl) if len(pnl)>1 else None, stops=sum(v["stop"] for v in book),
                hours=sum(v["seconds"] for v in book)/3600, trend=sum(v["trend"] for v in book))
