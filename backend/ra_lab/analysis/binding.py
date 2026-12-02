import json
import numpy as np
import pandas as pd
from ..config import load, path
from ..errors import MissingInput
from ..ingest.uniprot import antigen_gene
from .antigens import human_only
from .. import predictors


def auc(labels, scores):
    labels = np.asarray(labels, dtype=bool)
    scores = np.asarray(scores, dtype=float)
    pos, neg = scores[labels], scores[~labels]
    if len(pos) == 0 or len(neg) == 0:
        return None
    ranks = pd.Series(np.concatenate([pos, neg])).rank().values
    u = ranks[: len(pos)].sum() - len(pos) * (len(pos) + 1) / 2
    return float(u / (len(pos) * len(neg)))


def pick_peptides(ep, cfg):
    b = cfg["binding"]
    ep = human_only(ep)
    ep = ep.assign(gene=ep["antigen"].map(antigen_gene)).dropna(subset=["gene"])
    ep = ep[ep["peptide"].str.len().between(b["peptide_min_len"], b["peptide_max_len"])]
    ep = ep.assign(
        _mod=ep["modified"].fillna(False).astype(bool) if "modified" in ep else False,
        _cit=ep["citrullinated"].fillna(False).astype(bool) if "citrullinated" in ep else False,
    )
    peps = ep.groupby("peptide").agg(
        gene=("gene", "first"), n_records=("peptide", "size"),
        n_unmodified=("_mod", lambda s: int((~s.astype(bool)).sum())),
        n_citrullinated=("_cit", lambda s: int(s.astype(bool).sum())),
    ).reset_index()
    peps["only_modified"] = peps["n_unmodified"] == 0
    peps = peps.sort_values("n_records", ascending=False).head(b.get("max_peptides", 3000))
    return peps


def accuracy(ep, preds, alleles, min_pairs, threshold):
    if "modified" in ep:
        ep = ep[~ep["modified"].fillna(False).astype(bool)]
    lab = ep[ep["allele"].isin(alleles) & ep["qualitative"].astype(str).str.match(r"^(Positive|Negative)")].copy()
    lab["label"] = lab["qualitative"].str.startswith("Positive")
    lab = lab.groupby(["peptide", "allele"])["label"].max().reset_index()
    m = lab.merge(preds, on=["peptide", "allele"]).dropna(subset=["percentile_rank"])
    rep = {"n_labeled_pairs": int(len(m)), "n_positive": int(m["label"].sum()), "auc": None, "sensitivity_at_threshold": None,
           "note": "Unmodified peptides only. IEDB T-cell assay outcome is a proxy for presentation; a negative assay does not prove non-binding"}
    if len(m) >= min_pairs:
        rep["auc"] = auc(m["label"], -m["percentile_rank"])
        pos = m[m["label"]]
        if len(pos):
            rep["sensitivity_at_threshold"] = float((pos["percentile_rank"] <= threshold).mean())
    return rep


def run():
    cfg = load()
    b = cfg["binding"]
    fp = path("processed", "iedb_epitopes.parquet")
    if not fp.exists():
        raise MissingInput("iedb_epitopes.parquet missing; run IEDB ingest first")
    ep = pd.read_parquet(fp)
    peps = pick_peptides(ep, cfg)
    if peps.empty:
        raise MissingInput("no peptides mapped to RA antigens in IEDB table")
    alleles = b["alleles"]
    pairs = [(p, a) for p in peps["peptide"] for a in alleles]
    if b["predictor"] == "precomputed":
        preds = predictors.load_precomputed()
    else:
        preds = predictors.predict_iedb(pairs, path("processed", "binding_predictions.parquet"))
    preds = preds[preds["peptide"].isin(peps["peptide"]) & preds["allele"].isin(alleles)]
    long = preds.merge(peps[["peptide", "gene", "only_modified", "n_citrullinated"]], on="peptide")
    long["binder"] = long["percentile_rank"] <= b["binder_rank_threshold"]
    long.to_parquet(path("results", "binding_long.parquet"), index=False)
    matrix = long.pivot_table(index="peptide", columns="allele", values="percentile_rank", aggfunc="min")
    matrix.to_parquet(path("results", "binding_matrix.parquet"))
    acc = accuracy(ep, preds, alleles, cfg["validation"]["min_labeled_pairs"], b["binder_rank_threshold"])
    path("results", "binding_accuracy.json").write_text(json.dumps(acc, indent=2))
    return long