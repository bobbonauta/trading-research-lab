"""Resume EXP-039 or audit the frozen EXP-030 archive. Run only from the TRL workspace."""
import hashlib
import json
from trl027_data import ROOT, save


def ready():
    catalog = ROOT / "catalog.json"
    if not catalog.exists():
        return False
    items = json.loads(catalog.read_bytes())
    for name, spec in items.items():
        if not spec["reason"] and not spec.get("depth"):
            return False
        for tf, row in spec.get("bars", {}).items():
            file = ROOT / f"{name}-{tf}.npy"
            if not file.exists() or hashlib.sha256(file.read_bytes()).hexdigest() != row[3]:
                return False
    return bool(items)


def resume():
    from trl034 import OUT, original, survey, prepare039
    import trl034_train as trainer
    from trl034_report import finish
    if not ready():
        raise RuntimeError("Missing or modified EXP-030 archive")
    if not (OUT/"before.json").exists():
        original()
    progress=OUT/"progress.json"
    previous=json.loads(progress.read_bytes()) if progress.exists() else {}
    coverage=OUT/"coverage.json"
    inventory=OUT/"inventory.json"
    protected={p:p.read_bytes() for p in (coverage,inventory) if p.exists()}
    try:
        survey()
        data=prepare039()
        # Compatibility of the completed run after retiring the unused two-epoch
        # entry point and adding order verification. Both hashes include code.
        training=Path(trainer.__file__).read_bytes().replace(b"\r\n",b"\n")
        fingerprint=hashlib.sha256(data[-1].encode()+training).hexdigest()[:16]
        archive=None
        if (previous.get("version")=="e009c823632700e8" and previous.get("stage")=="frozen"
                and fingerprint=="3a9f53a927d08e9b" and data[-1]=="3315a21a3e46267c"):
            archive=previous["version"]
        if previous and not archive and (previous["schema"]!=data[-1] or previous["version"]!=fingerprint):
            current=json.loads(coverage.read_bytes())
            old=json.loads(protected[coverage])
            diff=[n for n in sorted(set(old)|set(current))
                  if old.get(n,{}).get("sha")!=current.get(n,{}).get("sha")]
            raise RuntimeError(f"Inputs changed. Frozen evidence retained. Check source and {diff}")
    except BaseException:
        if previous:
            for p,raw in protected.items():
                save(p,raw)
        raise
    if previous.get("stage")=="frozen":
        version=previous["version"]
        blob=(OUT/(version+"-frozen.pt")).read_bytes()
        if hashlib.sha256(blob[32:]).digest()!=blob[:32]:
            raise RuntimeError("Frozen snapshot damaged")
        state=trainer.torch.load(trainer.io.BytesIO(blob[32:]),map_location="cpu",weights_only=False)
        if (state["info"]["version"]!=version or state["info"]["stage"]!="frozen" or
                state["order_hash"]!={k:hashlib.sha256(a.tobytes()).hexdigest() for k,a in data[4].items()}):
            raise RuntimeError("Frozen identity mismatch")
        if all((OUT/f"{version}-{mode}{i}.json").exists()
               for mode in ("fixed","trailing","benchmark") for i in (0,1)):
            print("Frozen version verified, no new mature training interval",version)
            return
        # A partial evaluation must reuse exactly the saved model and scaling.
        net=trainer.Shared(106).cuda()
        net.load_state_dict(state["net"])
        net.eval()
        for i in range(0,len(data[0]),32768):
            a=data[0][i:i+32768]
            a[:]=trainer.np.clip((a-state["mu"])/state["std"],-8,8)
        return finish(net,version,*data)
    net,version=trainer.train(*data)
    finish(net,version,*data)


if __name__ == "__main__":
    import sys
    from trl034 import original
    if sys.argv[1:]==["--exp030"]:
        original()
    elif sys.argv[1:]==["--exp039"]:
        resume()
    elif sys.argv[1:]==["--exp041"]:
        from trl035 import run
        run()
    elif sys.argv[1:]==["--observe046"]:
        from trl041 import observe
        observe()
    elif sys.argv[1:]==["--candidate"]:
        from trl042 import run
        run()
    elif sys.argv[1:]==["--stop"]:
        from trl038 import stop
        stop()
        if (ROOT/"047").exists(): (ROOT/"047/stop").touch()
    elif sys.argv[1:]==["--reference"]:
        from trl038 import run
        run()
    elif not sys.argv[1:]:
        import subprocess
        from pathlib import Path
        if (ROOT/"047/memory.pt").exists():
            subprocess.Popen([sys.executable,"-B","-u",str(Path(__file__).resolve()),"--candidate"],
                creationflags=subprocess.CREATE_NO_WINDOW,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
        from trl038 import run
        run()
    else:
        raise SystemExit("lab.py [--candidate|--reference|--observe046|--stop|--exp030|--exp039|--exp041]")
