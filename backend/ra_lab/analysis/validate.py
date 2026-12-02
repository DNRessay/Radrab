import hashlib
import json
import pandas as pd
from ..config import load, path
from ..ingest.uniprot import antigen_gene
from .. import hla


def check(name, status, detail=""):
    return {"name": name, "status": status, "detail": detail}


def snapshot():
    snap = {}
    for fp in sorted(path("processed", "x").parent.glob("*.parquet")):
        snap[fp.name] = hashlib.sha256(fp.read_bytes()).hexdigest()
    path("results", "snapshot.json").write_text(json.dumps(snap, indent=2))
    return snap


def run():
    cfg = load()
    v = cfg["validation"]
    checks = []
    ok = hla.normalize("HLA-DRB1*0401") == "DRB1*04:01" and hla.normalize("HLA-DR4") is None
    checks.append(check("hla_normalizer", "pass" if ok else "fail"))

    ip = path("processed", "imgt_hla.parquet")
    if ip.exists():
        al = set(pd.read_parquet(ip)["allele"])
        need = {"DRA*01:01", v["benchmark_allele"]}
        miss = need - al
        checks.append(check("imgt_reference_alleles", "fail" if miss else "pass", f"missing {sorted(miss)}" if miss else ""))
    else:
        checks.append(check("imgt_reference_alleles", "skipped", "imgt_hla.parquet missing"))

    ep_fp, bl = path("processed", "iedb_epitopes.parquet"), path("results", "binding_long.parquet")
    if ep_fp.exists():
        ep = pd.read_parquet(ep_fp)
        ep = ep.assign(gene=ep["antigen"].map(antigen_gene))
        for gene in v["benchmark_antigens"]:
            n = int(((ep["gene"] == gene) & (ep["allele"] == v["benchmark_allele"])).sum())
            checks.append(check(f"iedb_has_{gene}_{v['benchmark_allele']}", "pass" if n else "fail", f"{n} records"))
        if bl.exists():
            long = pd.read_parquet(bl)
            for gene in v["benchmark_antigens"]:
                sub = long[(long["gene"] == gene) & (long["allele"] == v["benchmark_allele"])]
                total = len(sub)
                if "only_modified" in sub:
                    sub = sub[~sub["only_modified"].fillna(False).astype(bool)]
                if sub.empty:
                    detail = "no predictions for gene/allele" if total == 0 else f"all {total} predictions are for modified-only peptides, which sequence predictors cannot score"
                    checks.append(check(f"predicted_binders_{gene}", "skipped", detail))
                else:
                    frac = float(sub["binder"].mean())
                    checks.append(check(f"predicted_binders_{gene}", "pass" if frac >= v["min_benchmark_binder_fraction"] else "fail",
                                        f"{frac:.2f} of {len(sub)} peptides"))
        else:
            checks.append(check("predicted_binders", "skipped", "binding_long.parquet missing"))
    else:
        checks.append(check("iedb_benchmark", "skipped", "iedb_epitopes.parquet missing"))

    ap = path("results", "binding_accuracy.json")
    if ap.exists():
        acc = json.loads(ap.read_text())
        if acc["auc"] is None:
            checks.append(check("binding_auc", "skipped", f"{acc['n_labeled_pairs']} labeled pairs"))
        else:
            checks.append(check("binding_auc", "pass" if acc["auc"] >= v["min_auc"] else "fail", f"auc {acc['auc']:.2f} on {acc['n_labeled_pairs']} pairs"))
    else:
        checks.append(check("binding_auc", "skipped", "binding_accuracy.json missing"))

    snap = snapshot()
    statuses = [c["status"] for c in checks]
    rep = {"checks": checks, "overall": "fail" if "fail" in statuses else ("incomplete" if "skipped" in statuses else "pass"),
           "snapshot_files": len(snap)}
    path("results", "validation.json").write_text(json.dumps(rep, indent=2))
    return rep