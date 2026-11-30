import json
from datetime import datetime, timezone
import pandas as pd
from .config import load, path

FILES = {
    "antigens": ("results", "antigens.parquet"),
    "coverage": ("results", "coverage.parquet"),
    "candidate_sets": ("results", "candidate_sets.parquet"),
    "trials": ("processed", "trials.parquet"),
}
JSONS = {"quality": "quality.json", "binding_accuracy": "binding_accuracy.json",
         "validation": "validation.json", "structure_jobs": "structure_jobs/jobs.json"}


def _records(df):
    return json.loads(df.to_json(orient="records", double_precision=4))


def write(name, obj):
    path("frontend_data", f"{name}.json").write_text(json.dumps(obj))


def run():
    cfg = load()
    exported = []
    for name, (kind, fn) in FILES.items():
        fp = path(kind, fn)
        if fp.exists():
            write(name, _records(pd.read_parquet(fp)))
            exported.append(name)
    for name, fn in JSONS.items():
        fp = path("results", fn)
        if fp.exists():
            write(name, json.loads(fp.read_text()))
            exported.append(name)
    bl = path("results", "binding_long.parquet")
    if bl.exists():
        long = pd.read_parquet(bl)
        top = long.groupby("peptide")["binder"].sum().sort_values(ascending=False).head(cfg["export"]["max_peptides"]).index
        write("binding", _records(long[long["peptide"].isin(top)]))
        exported.append("binding")
    rp = path("results", "report.md")
    if rp.exists():
        write("report", {"markdown": rp.read_text()})
        exported.append("report")
    meta = {"generated_at": datetime.now(timezone.utc).isoformat(timespec="seconds"), "synthetic": False, "files": exported}
    write("meta", meta)
    return meta
