"""Read-only MT5 acquisition, frozen 2026 cohort. Local artifacts stay under data/."""
import os, sys, json, hashlib, shutil, time
from pathlib import Path
from datetime import datetime, timezone
import numpy as np

ROOT = Path("data/trl027")
TERMINAL = Path("MT5-TRL").resolve()
ROOT.mkdir(exist_ok=True, parents=True)
sys.path.insert(0,"tmp/trl021")
END = 1798156800  # exclusive 25 December UTC nominal
START = 1767225600


def save(path, data):
    tmp = path.with_suffix(path.suffix+".part")
    with tmp.open("wb") as f:
        f.write(data)
        f.flush()
        os.fsync(f.fileno())
    for attempt in range(10):
        try:
            tmp.replace(path)
            break
        except PermissionError:
            if attempt==9:
                raise
            time.sleep(.2)


def dump(path, obj):
    save(path,json.dumps(obj,allow_nan=False,sort_keys=True,indent=1).encode())


def connect():
    import MetaTrader5 as m
    if not m.initialize(str(TERMINAL/"terminal64.exe"),portable=True,timeout=20000):
        raise RuntimeError("Dedicated demo unavailable")
    guard(m)
    return m


def guard(m):
    t,a=m.terminal_info(),m.account_info()
    if not (t and a and t.connected and a.trade_mode==m.ACCOUNT_TRADE_MODE_DEMO
            and a.server=="ICMarketsEU-Demo" and Path(t.data_path)==TERMINAL
            and Path(t.path)==TERMINAL and a.currency=="USD"):
        raise RuntimeError("TRL demo required")


def reason(v):
    if v.trade_mode!=4 or v.custom:
        return "not fully tradable"
    if v.expiration_time or v.start_time or "_CFD" in v.name or v.path.startswith("Bonds") or "Futures" in v.path:
        return "expiry or rollover unverified"
    if v.path.startswith("Stock"):
        return "equity fees and corporate actions unverified"
    if v.currency_profit!="USD" and not (v.currency_base=="USD" and v.path.startswith("Forex")):
        return "historical cross conversion missing"
    if v.trade_calc_mode not in (0,2,5) or v.trade_tick_size!=10**(-v.digits):
        return "unsupported contract grid"
    if not all(x>0 for x in (v.trade_contract_size,v.volume_min,v.volume_step,v.volume_max)):
        return "incomplete contract"
    if not (v.path.startswith(("Crypto","Forex","Indices")) or
            ("Metals" in v.path or "Energies Spot" in v.path)):
        return "unverified cost or rollover"
    return ""


def acquire():
    m=connect()
    all_symbols=m.symbols_get()
    if not all_symbols or shutil.disk_usage(ROOT).free<15*2**30:
        raise RuntimeError("catalog or free space")
    keys="path currency_base currency_profit currency_margin trade_calc_mode trade_mode trade_contract_size trade_tick_size trade_tick_value trade_tick_value_loss spread swap_mode swap_long swap_short swap_rollover3days volume_min volume_max volume_step trade_stops_level margin_initial margin_maintenance start_time expiration_time digits visible".split()
    catalog={}
    for v in all_symbols:
        item={k:getattr(v,k) for k in keys}
        item.update(reason=reason(v),sessions=None,commission=None,depth=None)
        catalog[v.name]=item
    dump(ROOT/"catalog.json",catalog)
    for n,item in catalog.items():
        if item["reason"]:
            continue
        guard(m)
        if not n.replace("_","").replace("-","").isalnum():
            item["reason"]="unsupported identifier"
            continue
        print(n,flush=True)
        try:
            if not m.symbol_select(n,True):
                item["reason"]="not selectable"
                continue
            v=m.symbol_info(n)
            group=v.path.split(chr(92))[0]
            item["usd_base"]=v.currency_profit!="USD"
            item["commission"]=3.5 if group=="Forex" or "Metals" in v.path else 0
            item["commission_source"]="research assumption per lot per side"
            item["margin_ratio"]=None
            for _ in range(10):
                v=m.symbol_info(n)
                if v.ask>0 and v.bid>0:
                    vals=[m.order_calc_margin(side,n,v.volume_min,price) for side,price in
                          [(m.ORDER_TYPE_BUY,v.ask),(m.ORDER_TYPE_SELL,v.bid)]]
                    if all(vals) and min(vals)>0:
                        item["margin_ratio"]=max(vals)/(v.volume_min*v.trade_contract_size*(1 if item["usd_base"] else v.bid))
                        break
                time.sleep(.2)
            if not item["margin_ratio"] or not v.trade_tick_value:
                item["reason"]="margin or tick value unavailable"
                continue
            for k in keys:
                if k!="visible":
                    item[k]=getattr(v,k)
            item["bars"]={}
            for tf in ("M5","M1","M15","M30","H1","H4","H8","D1","W1","MN1"):
                path=ROOT/(n+"-"+tf+".npy")
                check=path.with_suffix(".sha256")
                if path.exists() and check.exists() and hashlib.sha256(path.read_bytes()).hexdigest()==check.read_text():
                    r=np.load(path,allow_pickle=False)
                else:
                    r=m.copy_rates_range(n,getattr(m,"TIMEFRAME_"+tf),datetime.fromtimestamp(START,timezone.utc),
                                         datetime.fromtimestamp(END-1,timezone.utc))
                    if r is None or len(r)<2:
                        if tf in ("M5","M1"):
                            r=m.copy_rates_from(n,getattr(m,"TIMEFRAME_"+tf),
                                                datetime.fromtimestamp(END-1,timezone.utc),min(99999,m.terminal_info().maxbars-1))
                        if r is None or len(r)<2:
                            continue
                    r=r[(r["time"]>=START)&(r["time"]<END)]
                    if not len(r) or (np.diff(r["time"])<=0).any():
                        continue
                    import io
                    buf=io.BytesIO()
                    np.save(buf,r,allow_pickle=False)
                    save(path,buf.getvalue())
                    save(check,hashlib.sha256(buf.getvalue()).hexdigest().encode())
                item["bars"][tf]=[len(r),int(r["time"][0]),int(r["time"][-1]),check.read_text()]
                if tf=="M5":
                    item["depth"]=item["bars"][tf][:3]
                    item["observed_hours"]=sorted(set((r["time"]//3600%24).tolist()))
            if not item["depth"] or item["depth"][1]>=1788220800:
                item["reason"]="no training M5"
        finally:
            if not item["visible"]:
                m.symbol_select(n,False)
            dump(ROOT/"catalog.json",catalog)
    m.shutdown()


if __name__=="__main__":
    acquire()


def bid_minutes(ticks, point, dtype):
    """Native Bid bars. Count Bid updates only, leave no-trade volume at zero."""
    if ticks is None or not len(ticks):
        return np.empty(0,dtype)
    if np.any(np.diff(ticks["time_msc"])<0):
        raise ValueError("Tick order")
    q=ticks[(ticks["flags"]&2)!=0]
    if not len(q):
        return np.empty(0,dtype)
    minute=q["time"]//60
    j=np.r_[0,np.flatnonzero(np.diff(minute))+1]
    result=np.zeros(len(j),dtype)
    result["time"]=minute[j]*60
    b=q["bid"]
    result["open"]=b[j]
    result["high"]=np.maximum.reduceat(b,j)
    result["low"]=np.minimum.reduceat(b,j)
    result["close"]=b[np.r_[j[1:],len(b)]-1]
    result["tick_volume"]=np.diff(np.r_[j,len(b)])
    result["spread"]=np.rint(np.minimum.reduceat(q["ask"]-b,j)/point)
    return result[(result["low"]>0)&(result["spread"]>=0)]
