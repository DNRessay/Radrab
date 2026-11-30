import os
from pathlib import Path
import yaml

ROOT = Path(__file__).resolve().parent.parent


def load():
    with open(ROOT / "config.yaml") as f:
        cfg = yaml.safe_load(f)
    base = Path(os.environ["RA_LAB_DATA"]) if os.environ.get("RA_LAB_DATA") else None
    paths = {}
    for k, v in cfg["paths"].items():
        if base and k != "frontend_data":
            paths[k] = base / Path(v).name
        elif base:
            paths[k] = base / "frontend_data"
        else:
            paths[k] = (ROOT / v).resolve()
    cfg["abs_paths"] = paths
    return cfg


def path(kind, *parts):
    p = load()["abs_paths"][kind].joinpath(*parts)
    p.parent.mkdir(parents=True, exist_ok=True)
    return p
