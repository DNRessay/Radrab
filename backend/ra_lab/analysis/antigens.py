import glob
import numpy as np
import pandas as pd
from scipy import stats
from ..config import load, path
from ..errors import MissingInput
from ..ingest.uniprot import antigen_gene


def human_only(ep):
    if "species" in ep and ep["species"].notna().any():
        return ep[ep["species"].astype(str).str.contains("homo sapiens", case=False, na=False)]
    return ep


def epitope_table(ep):
    ep = human_only(ep)
    ep = ep.assign(gene=ep["antigen"].map(antigen_gene)).dropna(subset=["gene"])
    if "citrullinated" not in ep:
        ep = ep.assign(citrullinated=False)
    g = ep.groupby("gene").agg(
        n_epitopes=("peptide", "nunique"),
        n_citrullinated=("citrullinated", lambda s: int(s.fillna(False).astype(bool).sum())),
        n_records=("peptide", "size"),
        n_drb1_alleles=("allele", lambda s: s.dropna().loc[lambda x: x.str.startswith("DRB1*")].nunique()),
        n_positive=("qualitative", lambda s: int(s.astype(str).str.startswith("Positive").sum())),
    ).reset_index()
    return g


def diff_expression(expr, samples, genes, log2=True):
    case = samples.loc[samples["group"] == "case", "sample"]
    ctrl = samples.loc[samples["group"] == "control", "sample"]
    case = [c for c in case if c in expr.columns]
    ctrl = [c for c in ctrl if c in expr.columns]
    rows = []
    if len(case) < 2 or len(ctrl) < 2:
        return pd.DataFrame(columns=["gene", "log2fc", "p_value", "n_case", "n_control"])
    for gene in genes:
        if gene not in expr.index:
            continue
        a = expr.loc[gene, case].astype(float).values
        b = expr.loc[gene, ctrl].astype(float).values
        fc = a.mean() - b.mean() if log2 else np.log2((a.mean() + 1e-9) / (b.mean() + 1e-9))
        p = stats.ttest_ind(a, b, equal_var=False).pvalue
        rows.append({"gene": gene, "log2fc": float(fc), "p_value": float(p), "n_case": len(case), "n_control": len(ctrl)})
    return pd.DataFrame(rows)


def rank_pct(s):
    return s.rank(pct=True) if s.notna().any() else s


def score(table, weights):
    t = table.copy()
    comps = {"epitopes": rank_pct(t["n_epitopes"]), "expression": rank_pct(t["mean_log2fc"]),
             "gwas": (t["n_gwas_hits"].fillna(0) > 0).astype(float)}
    avail = {k: v for k, v in comps.items() if v.notna().any() and (k != "expression" or t["mean_log2fc"].notna().any())}
    total = sum(weights[k] for k in avail)
    t["score"] = sum(weights[k] * avail[k].fillna(0) for k in avail) / total
    t["score_components"] = ",".join(sorted(avail))
    return t.sort_values("score", ascending=False).reset_index(drop=True)


def run():
    cfg = load()
    fp = path("processed", "iedb_epitopes.parquet")
    if not fp.exists():
        raise MissingInput("iedb_epitopes.parquet missing; run IEDB ingest first")
    t = epitope_table(pd.read_parquet(fp))
    if t.empty:
        raise MissingInput("no IEDB epitopes mapped to known RA antigen genes")
    genes = t["gene"].tolist()
    expr_rows = []
    for ef in glob.glob(str(path("processed", "geo_*_expr.parquet"))):
        sf = ef.replace("_expr.parquet", "_samples.parquet")
        samples = pd.read_parquet(sf)
        d = diff_expression(pd.read_parquet(ef), samples, genes, bool(samples["log2"].iloc[0]))
        d["dataset"] = samples["accession"].iloc[0]
        expr_rows.append(d)
    if expr_rows:
        e = pd.concat(expr_rows)
        agg = e.groupby("gene").agg(
            mean_log2fc=("log2fc", "mean"),
            n_datasets=("dataset", "nunique"),
            n_datasets_up=("log2fc", lambda s: int((s > 0).sum())),
        ).reset_index()
        t = t.merge(agg, on="gene", how="left")
        e.to_parquet(path("results", "antigen_expression.parquet"), index=False)
    else:
        t["mean_log2fc"], t["n_datasets"], t["n_datasets_up"] = np.nan, 0, 0
    gw = path("processed", "gwas_ra.parquet")
    if gw.exists():
        g = pd.read_parquet(gw).groupby("gene").agg(n_gwas_hits=("snp", "size"), best_gwas_p=("p_value", "min")).reset_index()
        t = t.merge(g, on="gene", how="left")
    else:
        t["n_gwas_hits"], t["best_gwas_p"] = np.nan, np.nan
    um = path("processed", "antigen_map.parquet")
    if um.exists():
        t = t.merge(pd.read_parquet(um)[["gene", "uniprot"]], on="gene", how="left")
    out = score(t, cfg["antigens"]["weights"])
    out.to_parquet(path("results", "antigens.parquet"), index=False)
    return out