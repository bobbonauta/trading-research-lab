"""EXP-030 local evidence, chronological decision gate, diagnostic snapshots."""
import json, csv, io, math
from collections import Counter, defaultdict
import numpy as np
from trl027_data import ROOT, TERMINAL, dump, save
from trl027_eval import read_inputs, decisions, calibrate, group, UTC, datetime, KEYS


def gate(base,stress,ref,hard):
    for case,control in ((base,ref),(stress,hard)):
        s=case["stats"]
        if not (s["active_days"]>=30 and s["net"]>max(0,control["stats"]["net"])
                and (s["pf"] is None or s["pf"]>1) and s["dd"]<.02 and not s["uncertain"]
                and not control["stats"]["uncertain"] and (s["concentration"] or 1)<=.5
                and sum(c["entries"]>=30 for c in case["counters"].values())>=2):
            return False
    values=[v for v in stress["daily"].values() if abs(v)>1e-8]
    wins=sum(v>0 for v in values)
    return sum(math.comb(len(values),k) for k in range(wins,len(values)+1))/2**len(values)<=.025


def report():
    progress=json.loads((ROOT/"progress.json").read_bytes())
    version=progress["version"]
    cat=json.loads((ROOT/"catalog.json").read_bytes())
    runs={k:json.loads((ROOT/(version+"-"+k+".json")).read_bytes())
          for k in ("benchmark0","benchmark1","fixed0","fixed1","trailing0","trailing1")}
    accepted=[mode for mode in ("fixed","trailing") if gate(runs[mode+"0"],runs[mode+"1"],
                                                         runs["benchmark0"],runs["benchmark1"])]
    inputs=list(read_inputs(version,cat))
    table=calibrate(inputs)
    events,cal=decisions(inputs,table)
    out=io.StringIO()
    writer=csv.writer(out)
    writer.writerow(["symbol","category","status","cause","start_M5","end_M5","bars_M5",
                     "breaks_M5","longest_break_minutes",*KEYS])
    for n,v in cat.items():
        diag=runs["fixed0"]["counters"].get(n,{})
        depth=v.get("depth")
        period=[datetime.fromtimestamp(i,UTC).isoformat() for i in depth[1:]] if depth else ["",""]
        gaps=["",""]
        if depth:
            stamps=np.load(ROOT/(n+"-M5.npy"),mmap_mode="r")["time"]
            missing=np.diff(stamps)-300
            gaps=[int((missing>0).sum()),int(missing.max(initial=0)//60)]
        writer.writerow([n,group(v),"training" if diag else "partial" if depth else "excluded",
                         v["reason"],*period,depth[0] if depth else 0,*gaps,*[diag.get(k,0) for k in KEYS]])
    save(ROOT/"diagnostics.csv",out.getvalue().encode("utf-8-sig"))
    remaining=set(runs["fixed0"]["counters"])
    for ts in sorted(events,reverse=True):
        for n in remaining.intersection(events[ts]):
            e=events[ts][n]
            direction={-1:"SHORT",0:"FLAT",1:"LONG"}[e[0]] if e[4] else "N/D"
            label="Dati insufficienti" if not e[4] else "Vantaggio insufficiente" if not e[0] else "Solo simulazione"
            probs=" / ".join(f"{p:.1%}" for p in e[6]) if e[4] and e[6] is not None else "N/D"
            text=(f"EXP-030 GRU {version} | STORICO, NON LIVE\n"
                  f"Barra M5 {datetime.fromtimestamp(ts,UTC):%Y-%m-%d %H:%M} server | {direction}\n"
                  f"P SHORT / FLAT / LONG: {probs}\n"
                  f"MN1-M1 con maschere | range M5 {e[2]:.6g}\n{label}\n"
                  f"Validazione: {'ammessa' if accepted else 'non ammessa'}")
            save(TERMINAL/"MQL5"/"Files"/("TRL027_"+n+".txt"),text.encode("ascii"))
            remaining.remove(n)
    compact=dict(progress=progress,accepted=accepted,calibration=np.average(
        [v[1:] for v in cal.values()],axis=0,weights=[v[0] for v in cal.values()]).tolist())
    for k,v in runs.items():
        totals=Counter()
        for c in v["counters"].values():
            totals.update(c)
        stats=v["stats"]
        if stats["n"]:
            stats["win_rate"]=stats["wins"]/stats["n"]
            stats["mean_minutes"]=60*stats["hours"]/stats["n"]
        sessions=defaultdict(Counter)
        for trade in v["book"]:
            hour=trade["entry"]//3600%24
            label=("00-08","08-16","16-24")[hour//8]
            sessions[label]["count"]+=1
            sessions[label]["net"]+=trade["net"]
        compact[k]=dict(stats=stats,reasons=totals,server_hours=sessions)
    dump(ROOT/"summary.json",compact)
    print("gate",accepted)


if __name__=="__main__":
    report()
