import re
import pandas as pd
from ..config import load, path
from ..errors import MissingInput
from .base import download_first, pick

SOURCE_ID = "gwas"
SPLIT = re.compile(r"\s*[,;]\s*|\s+-\s+")


def download():
    dest = path("raw", SOURCE_ID, "associations.tsv")
    if not dest.exists():
        download_first(
            SOURCE_ID, load()["gwas"]["urls"], dest,
            manual_hint="download the associations TSV from ebi.ac.uk/gwas/docs/file-downloads and save it as data/raw/gwas/associations.tsv",
        )


def extract(df, trait_regex):
    cols = list(df.columns)
    c_trait = pick(cols, ("disease/trait",), ("trait",))
    c_gene = pick(cols, ("mapped_gene",), ("mapped", "gene"))
    c_rep = pick(cols, ("reported", "gene"))
    c_p = pick(cols, ("p-value",), ("p_value",))
    c_snp = pick(cols, ("strongest", "snp"))
    c_or = pick(cols, ("or or beta",), ("or_or_beta",))
    c_pm = pick(cols, ("pubmed",))
    if c_trait is None or c_gene is None:
        raise MissingInput(f"GWAS: trait or gene column not found. Available: {cols}")
    sub = df[df[c_trait].astype(str).str.contains(trait_regex, case=False, na=False, regex=True)].copy()
    out = pd.DataFrame({
        "trait": sub[c_trait],
        "genes": sub[c_gene].fillna("").astype(str),
        "reported_genes": sub[c_rep].fillna("").astype(str) if c_rep else "",
        "snp": sub[c_snp] if c_snp else None,
        "p_value": pd.to_numeric(sub[c_p], errors="coerce") if c_p else None,
        "effect": pd.to_numeric(sub[c_or], errors="coerce") if c_or else None,
        "pubmed": sub[c_pm] if c_pm else None,
    })
    out["gene"] = (out["genes"] + "," + out["reported_genes"]).map(
        lambda s: sorted({g.strip().upper() for g in SPLIT.split(s) if g.strip() and g.strip() != "NR"})
    )
    return out.explode("gene").dropna(subset=["gene"]).reset_index(drop=True)


def clean():
    fp = path("raw", SOURCE_ID, "associations.tsv")
    if not fp.exists():
        raise MissingInput("data/raw/gwas/associations.tsv missing. Run download.")
    df = pd.read_csv(fp, sep="\t", low_memory=False)
    out = extract(df, load()["gwas"]["trait_regex"])
    out.to_parquet(path("processed", "gwas_ra.parquet"), index=False)
    return len(out)