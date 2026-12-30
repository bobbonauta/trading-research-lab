"""TRL-039 / EXP-044. Isolated development replay, no live weights or orders."""
import json
from collections import Counter
import numpy as np
from trl027 import TF, features, torch, nn
from trl027_audit import checked, DAY
from trl034 import OUT, ROOT, INC, FIT, CAL, LIMIT, START, clean, connect
from trl035 import STATE, read, digest
from trl037 import PARENT, model
import trl027_eval as ev
from trl027_report import gate


def mature(t, valid, begin, end):
    """Eligibility for updates only. Never filter decisions by future coverage."""
    return valid & (t >= begin) & (t + 3600 < end) & (np.roll(t, -12) == t + 3600)


def prepare(parent):
    old = json.loads((ROOT / "catalog.json").read_bytes())
    inventory = json.loads((OUT / "inventory.json").read_bytes())
    cat = {n: old[n] for n, v in inventory.items() if v["tier"] == "A"}

    def load(n, tf):
        spec = cat[n]["bars"].get(tf)
        if not spec:
            return None
        a = checked(ROOT / f"{n}-{tf}.npy", spec[3])
        return clean(a[(a["time"] >= START) & (a["time"] < LIMIT)])

    bars = {n: load(n, "M5") for n in cat}
    total = np.zeros((LIMIT-START)//300+1)
    count = total.copy()
    for r in bars.values():
        idx = (r["time"][1:]+300-START)//300
        ok = np.diff(r["time"]) == 300
        np.add.at(total, idx[ok], np.diff(np.log(r["close"]))[ok])
        np.add.at(count, idx[ok], 1)
    cross = total / np.maximum(count, 1)
    length = sum(map(len, bars.values()))
    x = np.empty((length, 106), np.float32)
    y = np.empty((length, 2, 5), np.float32)
    ts = np.empty(length, np.int64)
    valid = np.empty(length, bool)
    meta = {}
    offset = 0
    for n, r in bars.items():
        src = {tf: load(n, tf) for tf in TF if tf != "M5"}
        z, target, _, vol, cost = features(n, cat[n], r, cross, sources=src)
        sl = slice(offset, offset+len(r))
        ts[sl] = r["time"] + 300
        valid[sl] = (np.arange(len(r)) >= 11) & (z[:, 25] == 1)
        x[sl] = np.clip((z-parent["mu"])/parent["std"], -8, 8)
        y[sl] = target
        meta[n] = (offset, vol, cost, src["M1"])
        offset += len(r)
    print("prepared", len(cat), length, digest(x.tobytes())[:16], digest(y.tobytes())[:16], flush=True)
    return cat, bars, meta, x, y, ts, valid


def replay(parent, data):
    cat, bars, meta, x, y, ts, valid = data
    ref, net = model(parent).eval(), model(parent)
    opt = torch.optim.AdamW(net.parameters(), lr=.001)
    opt.load_state_dict(parent["opt"])
    X, Y = torch.from_numpy(x).cuda(), torch.from_numpy(y).cuda()
    offsets = torch.arange(-11, 1, device="cuda")
    eligible = np.flatnonzero((ts >= INC) & (ts < LIMIT) & valid)
    order = eligible[np.argsort(ts[eligible], kind="stable")]
    trainable = valid.copy()
    for n, (off, *_) in meta.items():
        end = off + len(bars[n])
        trainable[max(off, end-12):end] = False
    history = np.flatnonzero(mature(ts, trainable, START, FIT))
    history = history[np.argsort(ts[history], kind="stable")]
    ids = order[mature(ts, trainable, CAL, LIMIT)[order]]
    recall = history[np.linspace(0, len(history)-1, len(ids)//10, dtype=int)]
    if len(recall) > len(history) or not len(history):
        raise ValueError("Insufficient replay history")
    frozen = np.zeros((len(x), 7), np.float32)
    progressive = np.zeros_like(frozen)

    @torch.no_grad()
    def infer(network, rows, out):
        network.eval()
        for i in range(0, len(rows), 2048):
            j = rows[i:i+2048]
            out[j] = network(X[torch.as_tensor(j, device="cuda")[:, None]+offsets])[:, 1].cpu().numpy()
        if not np.isfinite(out[rows]).all():
            raise ValueError("Nonfinite prediction")

    infer(ref, order[ts[order] < CAL], frozen)
    progressive[:] = frozen
    cursor = 0
    steps = 0
    for day in range(CAL, LIMIT, DAY):
        a, b = np.searchsorted(ts[order], [day, day+DAY])
        infer(ref, order[a:b], frozen)
        infer(net, order[a:b], progressive)
        if day == CAL and not np.array_equal(frozen[order[a:b]], progressive[order[a:b]]):
            raise ValueError("Starting models differ")
        lo, hi = np.searchsorted(ts[ids]+3600, [day, day+DAY])
        new = ids[lo:hi]
        end = cursor + len(new)//10
        batch = np.r_[recall[cursor:end], new]
        cursor = end
        net.train()
        for j in torch.as_tensor(batch, device="cuda").split(2048):
            if not len(j):
                continue
            p = net(X[j[:, None]+offsets])
            target = Y[j]
            ce = nn.functional.cross_entropy(p[:, :, :3].reshape(-1, 3), target[:, :, 0].long().flatten())
            reg = nn.functional.smooth_l1_loss(p[:, :, 3:], target[:, :, 1:], reduction="none")
            loss = ce + .5*reg[:, :, :2].mean() + .5*reg[:, :, 2:].mean()
            opt.zero_grad(set_to_none=True)
            loss.backward()
            nn.utils.clip_grad_norm_(net.parameters(), 1., error_if_nonfinite=True)
            opt.step()
            steps += 1
    if int(opt.state_dict()["state"][0]["step"]) != 36301+steps:
        raise ValueError("AdamW lineage")
    print("new, replay, steps", len(ids), cursor, steps, flush=True)
    return frozen, progressive


def signals(data, predictions, table=None):
    cat, bars, meta, _, y, ts, valid = data
    inputs, masks, minutes = [], {}, {}
    raw = Counter()
    diagnostic = Counter()
    for n, r in bars.items():
        off, vol, cost, minutes[n] = meta[n]
        t = r["time"]+300
        ii = np.flatnonzero((t >= INC) & (t < LIMIT) & (np.arange(len(t)) >= 11))
        masks[n] = valid[off:off+len(t)]
        pred = predictions[off+ii]
        prob = np.exp(pred[:, :3]-pred[:, :3].max(1, keepdims=True))
        prob /= prob.sum(1, keepdims=True)
        side = prob.argmax(1)
        key = side*10 + np.minimum(9, (prob.max(1)*10).astype(int))
        raw.update(side[(t[ii] >= CAL) & masks[n][ii]].tolist())
        # Directional labels in local range units only, never orders or portfolio P&L.
        complete = mature(t, masks[n], CAL, LIMIT)[ii]
        diagnostic["mature"] += int(complete.sum())
        for code, col in ((0, 2), (2, 1)):
            j = ii[complete & (side == code)]
            net = y[off+j, 1, col].astype(float)
            cost_r = cost[j]/vol[j]
            diagnostic[f"{code} count"] += len(j)
            diagnostic[f"{code} wins"] += int((net > 0).sum())
            diagnostic[f"{code} gross"] += float((net+cost_r).sum())
            diagnostic[f"{code} net"] += float(net.sum())
        inputs.append((n, cat[n], r, ii, t[ii], pred, prob, side, key, y[off+ii, 1], cost[ii], vol[ii]))
    print("direction totals", diagnostic, flush=True)
    if table is None:
        table = ev.calibrate(inputs, CAL, masks)
        print("calibration", len(table), sum(v[2] for v in table.values()),
              max(v[1] for v in table.values() if v[1] is not None))
        print("positive bins", [k for k, (_, lower, _) in table.items() if lower and lower > 0])
    events, scores = ev.decisions(inputs, table, CAL, LIMIT, masks, minutes)
    print("raw", raw, "accepted", Counter(v[0] for row in events.values() for v in row.values() if v[4]),
          "Brier", np.average([v[1] for v in scores.values()], weights=[v[0] for v in scores.values()]), flush=True)
    return events, table


def main():
    if digest(STATE.read_bytes()) != PARENT:
        raise ValueError("Unexpected parent")
    parent = read(STATE)
    if parent["stream"]["next"] != INC:
        raise ValueError("Wrong cutoff")
    data = prepare(parent)
    fixed, adaptive = replay(parent, data)
    control, table = signals(data, fixed)
    stream, _ = signals(data, adaptive, table)
    m = connect()
    old = ev.OCT
    ev.OCT = LIMIT
    cases = {}
    hashes = {}
    try:
        for name, events in (("adaptive", stream), ("frozen", control), ("trend", control)):
            for stress in (False, True):
                quotes = ev.Quotes(m)
                case = ev.simulate(events, data[0], data[1], quotes, name == "trend", stress, False)
                if any(hashes.get(k, h) != h for k, h in quotes.hashes.items()):
                    raise ValueError("Tick revision")
                hashes.update(quotes.hashes)
                stats = case["stats"]
                if abs(stats["gross"]-stats["net"]-stats["costs"]) > 1e-6:
                    raise ArithmeticError("Reconciliation")
                stats["missing"] = sum(c["missing_ticks"] for c in case["counters"].values())
                print(name, stress, stats, Counter(z["side"] for z in case["book"]), flush=True)
                cases[name, stress] = case
    finally:
        ev.OCT = old
        m.shutdown()
    ok = gate(*(cases[n, s] for n in ("adaptive", "trend") for s in (False, True)))
    ok &= all(cases["adaptive", s]["stats"]["net"] > cases["frozen", s]["stats"]["net"] for s in (False, True))
    print("ticks", len(hashes), digest(json.dumps(hashes, sort_keys=True).encode()),
          "pass", ok and not any(c["stats"]["missing"] for c in cases.values()))
    if digest(STATE.read_bytes()) != PARENT:
        raise ValueError("Parent changed")


if __name__ == "__main__":
    main()
