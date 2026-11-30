import io
import time
import pandas as pd
import requests
from .config import path
from .errors import MissingInput

IEDB_MHCII = "http://tools-cluster-interface.iedb.org/tools_api/mhcii/"


def parse_iedb_tsv(text):
    df = pd.read_csv(io.StringIO(text), sep="\t")
    col = next((c for c in df.columns if str(c).lower() in ("rank", "percentile_rank", "adjusted_rank")), None)
    if col is None:
        col = next((c for c in df.columns if "rank" in str(c).lower()), None)
    if col is None or df.empty:
        return None
    return float(pd.to_numeric(df[col], errors="coerce").min())


def iedb_rank(peptide, allele, method="recommended"):
    length = 15 if len(peptide) >= 15 else len(peptide)
    r = requests.post(
        IEDB_MHCII,
        data={"method": method, "sequence_text": peptide, "allele": f"HLA-{allele}", "length": str(length)},
        timeout=120,
    )
    r.raise_for_status()
    return parse_iedb_tsv(r.text)


def predict_iedb(pairs, cache_path, sleep=0.5):
    cache = pd.read_parquet(cache_path) if cache_path.exists() else pd.DataFrame(columns=["peptide", "allele", "percentile_rank"])
    done = set(zip(cache["peptide"], cache["allele"]))
    rows = []
    for i, (pep, al) in enumerate(pairs):
        if (pep, al) in done:
            continue
        try:
            rows.append({"peptide": pep, "allele": al, "percentile_rank": iedb_rank(pep, al)})
        except requests.RequestException:
            continue
        time.sleep(sleep)
        if len(rows) % 50 == 0:
            cache = pd.concat([cache, pd.DataFrame(rows)], ignore_index=True)
            cache.to_parquet(cache_path, index=False)
            rows = []
    if rows:
        cache = pd.concat([cache, pd.DataFrame(rows)], ignore_index=True)
        cache.to_parquet(cache_path, index=False)
    return cache


def load_precomputed():
    fp = path("raw", "binding", "predictions.csv")
    if not fp.exists():
        raise MissingInput("data/raw/binding/predictions.csv missing (columns: peptide, allele, percentile_rank)")
    df = pd.read_csv(fp)
    df["allele"] = df["allele"].str.replace("HLA-", "", regex=False)
    return df[["peptide", "allele", "percentile_rank"]]
