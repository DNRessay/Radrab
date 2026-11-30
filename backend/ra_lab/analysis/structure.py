import json
import pandas as pd
from ..config import load, path
from ..errors import MissingInput
from ..ingest import imgt_hla


def boltz_yaml(alpha, beta, peptide):
    return (
        "version: 1\nsequences:\n"
        f"  - protein:\n      id: A\n      sequence: {alpha}\n"
        f"  - protein:\n      id: B\n      sequence: {beta}\n"
        f"  - protein:\n      id: C\n      sequence: {peptide}\n"
    )


def run():
    cfg = load()
    lp = path("results", "binding_long.parquet")
    if not lp.exists():
        raise MissingInput("binding_long.parquet missing; run binding first")
    long = pd.read_parquet(lp)
    top = long.sort_values("percentile_rank").drop_duplicates(["peptide", "allele"]).head(cfg["structure"]["top_n"])
    alpha = imgt_hla.reference("DRA*01:01")
    if alpha is None:
        raise MissingInput("imgt_hla.parquet missing or lacks DRA*01:01")
    jobs = []
    for i, r in enumerate(top.itertuples()):
        beta = imgt_hla.reference(r.allele)
        if beta is None:
            continue
        name = f"job{i + 1:02d}_{r.allele.replace('*', '_').replace(':', '')}"
        path("results", "structure_jobs", f"{name}.yaml").write_text(boltz_yaml(alpha, beta, r.peptide))
        jobs.append({"job": name, "peptide": r.peptide, "allele": r.allele, "gene": r.gene,
                     "percentile_rank": float(r.percentile_rank), "status": "not_run"})
    path("results", "structure_jobs", "jobs.json").write_text(json.dumps(jobs, indent=2))
    return jobs
