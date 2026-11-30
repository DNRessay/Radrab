import json
import pandas as pd
from ..config import load, path
from ..errors import MissingInput


def population_coverage(binder_alleles, freqs):
    p = freqs[freqs["allele"].isin(binder_alleles)]["frequency"].sum()
    p = min(float(p), 1.0)
    return 1 - (1 - p) ** 2


def antigen_alleles(long):
    b = long[long["binder"]]
    return b.groupby("gene")["allele"].apply(lambda s: set(s)).to_dict()


def coverage_table(long, af):
    rows = []
    amap = antigen_alleles(long)
    for (pop, region), f in af.groupby(["population", "region"], dropna=False):
        known = set(f["allele"])
        for gene, alleles in amap.items():
            rows.append({
                "gene": gene, "population": pop, "region": region if pd.notna(region) else None,
                "coverage": population_coverage(alleles, f),
                "n_binder_alleles": len(alleles),
                "n_binder_alleles_with_frequency": len(alleles & known),
            })
    return pd.DataFrame(rows)


def greedy_sets(long, af, max_k=5):
    amap = antigen_alleles(long)
    out = []
    for (pop, region), f in af.groupby(["population", "region"], dropna=False):
        chosen, covered, last = [], set(), 0.0
        for _ in range(max_k):
            best, best_cov = None, last
            for gene, alleles in amap.items():
                if gene in chosen:
                    continue
                c = population_coverage(covered | alleles, f)
                if c > best_cov + 1e-9:
                    best, best_cov = gene, c
            if best is None:
                break
            chosen.append(best)
            covered |= amap[best]
            last = best_cov
            out.append({"population": pop, "region": region if pd.notna(region) else None,
                        "step": len(chosen), "added_gene": best, "set": ",".join(chosen), "coverage": best_cov})
    return pd.DataFrame(out)


def run():
    lp, fp = path("results", "binding_long.parquet"), path("processed", "allele_freq.parquet")
    if not lp.exists():
        raise MissingInput("binding_long.parquet missing; run binding first")
    if not fp.exists():
        raise MissingInput("allele_freq.parquet missing; see allele_freq ingest for the manual drop")
    long, af = pd.read_parquet(lp), pd.read_parquet(fp)
    cov = coverage_table(long, af)
    cov.to_parquet(path("results", "coverage.parquet"), index=False)
    greedy_sets(long, af).to_parquet(path("results", "candidate_sets.parquet"), index=False)
    return cov
