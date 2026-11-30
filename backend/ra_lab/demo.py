import random
from .config import path
from .export import write
from datetime import datetime, timezone

AA = "ACDEFGHIKLMNPQRSTVWY"


def run():
    rnd = random.Random(42)
    genes = [f"SYNTH_AG{i}" for i in range(1, 7)]
    alleles = ["DRB1*01:01", "DRB1*04:01", "DRB1*04:04", "DRB1*10:01"]
    pops = [("SYNTH_POP_A", "Region 1"), ("SYNTH_POP_B", "Region 2"), ("SYNTH_POP_C", "Region 3")]
    antigens = [{"gene": g, "n_epitopes": rnd.randint(3, 60), "n_records": rnd.randint(5, 90), "n_drb1_alleles": rnd.randint(1, 5),
                 "n_positive": rnd.randint(0, 30), "mean_log2fc": round(rnd.uniform(-0.5, 2), 2), "n_datasets": 2,
                 "n_datasets_up": rnd.randint(0, 2), "n_gwas_hits": rnd.randint(0, 3), "score": round(rnd.random(), 2)} for g in genes]
    antigens.sort(key=lambda r: -r["score"])
    binding = []
    for g in genes:
        for _ in range(8):
            pep = "".join(rnd.choice(AA) for _ in range(15))
            for a in alleles:
                rank = round(rnd.uniform(0.1, 60), 2)
                binding.append({"peptide": pep, "allele": a, "percentile_rank": rank, "gene": g, "binder": rank <= 10})
    coverage = [{"gene": g, "population": p, "region": r, "coverage": round(rnd.uniform(0.05, 0.8), 3),
                 "n_binder_alleles": rnd.randint(1, 4), "n_binder_alleles_with_frequency": rnd.randint(1, 4)}
                for g in genes for p, r in pops]
    write("antigens", antigens)
    write("binding", binding)
    write("coverage", coverage)
    write("candidate_sets", [])
    write("trials", [])
    write("validation", {"checks": [{"name": "synthetic_demo", "status": "skipped", "detail": "demo data"}], "overall": "incomplete", "snapshot_files": 0})
    write("binding_accuracy", {"n_labeled_pairs": 0, "n_positive": 0, "auc": None, "sensitivity_at_threshold": None, "note": "synthetic"})
    meta = {"generated_at": datetime.now(timezone.utc).isoformat(timespec="seconds"), "synthetic": True,
            "files": ["antigens", "binding", "coverage", "candidate_sets", "trials", "validation", "binding_accuracy"]}
    write("meta", meta)
    return meta
