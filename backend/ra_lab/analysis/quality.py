import json
import pandas as pd
from ..config import path


def _read(name):
    fp = path("processed", name)
    return pd.read_parquet(fp) if fp.exists() else None


def run():
    rep = {"tables": {}, "gaps": []}
    for name in ("iedb_epitopes", "imgt_hla", "allele_freq", "gwas_ra", "trials"):
        df = _read(f"{name}.parquet")
        rep["tables"][name] = None if df is None else len(df)
        if df is None:
            rep["gaps"].append(f"{name} not available")
    ep = _read("iedb_epitopes.parquet")
    if ep is not None and len(ep):
        rep["epitopes"] = {
            "unique_peptides": int(ep["peptide"].nunique()),
            "with_allele": int(ep["allele"].notna().sum()),
            "drb1_alleles": ep["allele"].dropna().loc[lambda s: s.str.startswith("DRB1*")].value_counts().head(25).to_dict(),
            "modified_flagged": int(ep["modified"].sum()),
        }
        if rep["epitopes"]["modified_flagged"]:
            rep["gaps"].append("some epitopes carry modifications (e.g. citrullination); sequence-only predictors ignore them")
    af = _read("allele_freq.parquet")
    if af is not None and len(af):
        per_pop = af.groupby("population")["allele"].nunique()
        rep["allele_freq"] = {
            "populations": int(af["population"].nunique()),
            "regions": sorted(af["region"].dropna().astype(str).unique().tolist()),
            "min_alleles_in_population": int(per_pop.min()),
        }
        thin = per_pop[per_pop < 5].index.tolist()
        if thin:
            rep["gaps"].append(f"populations with fewer than 5 alleles: {thin[:20]}")
    path("results", "quality.json").write_text(json.dumps(rep, indent=2, default=str))
    return rep
