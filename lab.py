"""Resume the frozen EXP-030 pipeline. Run only from the TRL workspace."""
import hashlib
import json
from trl027_data import ROOT, acquire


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


if __name__ == "__main__":
    if not ready():
        acquire()
        if not ready():
            raise RuntimeError("Acquisizione incompleta")
    from trl027 import main
    main()
    from trl027_report import report
    report()
