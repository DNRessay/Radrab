import pandas as pd
from ..config import ROOT, path
from ..errors import MissingInput
from .. import hla

SOURCE_ID = "allele_freq"
REQUIRED = ["population", "allele", "frequency"]
HELP = (
    "allele_freq is a manual drop. Export HLA class II allele frequencies from allelefrequencies.net "
    "(or another source) as CSV with columns population, allele, frequency (0-1) and optional region, sample_size, "
    "and save it as backend/inputs/allele_freq.csv (commit it) or data/raw/allele_freq/allele_freq.csv"
)


def locate():
    for fp in (path("raw", SOURCE_ID, "allele_freq.csv"), ROOT / "inputs" / "allele_freq.csv"):
        if fp.exists():
            return fp
    return None


def download():
    if locate() is None:
        raise MissingInput(HELP)


def clean():
    fp = locate()
    if fp is None:
        raise MissingInput(HELP)
    df = pd.read_csv(fp)
    missing = [c for c in REQUIRED if c not in df.columns]
    if missing:
        raise MissingInput(f"allele_freq.csv missing columns {missing}")
    df["allele"] = df["allele"].map(hla.normalize)
    df = df.dropna(subset=["allele"])
    if (df["frequency"] > 1).any() or (df["frequency"] < 0).any():
        raise MissingInput("frequency must be between 0 and 1")
    for c in ("region", "sample_size"):
        if c not in df.columns:
            df[c] = None
    g = df.groupby(["population", "region", "allele"], dropna=False).agg(
        frequency=("frequency", "sum"), sample_size=("sample_size", "max")
    ).reset_index()
    g.to_parquet(path("processed", "allele_freq.parquet"), index=False)
    return len(g)
