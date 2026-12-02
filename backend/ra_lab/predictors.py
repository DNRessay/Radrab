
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


def effective_length(peptide):
    return 15 if len(peptide) >= 15 else len(peptide)


def parse_batch(text, peptides):
    df = pd.read_csv(io.StringIO(text), sep="\t")
    col = next((c for c in df.columns if str(c).lower() in ("rank", "percentile_rank", "adjusted_rank")), None)
    if col is None:
        col = next((c for c in df.columns if "rank" in str(c).lower()), None)
    if col is None or df.empty or "seq_num" not in df.columns:
        return {}
    df = df.assign(_rank=pd.to_numeric(df[col], errors="coerce"))
    best = df.groupby("seq_num")["_rank"].min()
    return {peptides[int(i) - 1]: float(v) for i, v in best.items() if 1 <= int(i) <= len(peptides) and pd.notna(v)}


def iedb_batch(peptides, allele, length, method="recommended"):
    fasta = "\n".join(f">s{i + 1}\n{p}" for i, p in enumerate(peptides))
    r = requests.post(
        IEDB_MHCII,
        data={"method": method, "sequence_text": fasta, "allele": f"HLA-{allele}", "length": str(length)},
        timeout=300,
    )
    r.raise_for_status()
    return parse_batch(r.text, peptides)


def predict_iedb(pairs, cache_path, sleep=1.0, batch=50):
    cache = pd.read_parquet(cache_path) if cache_path.exists() else pd.DataFrame(columns=["peptide", "allele", "percentile_rank"])
    done = set(zip(cache["peptide"], cache["allele"]))
    todo = {}
    for pep, al in pairs:
        if (pep, al) not in done:
            todo.setdefault((al, effective_length(pep)), set()).add(pep)
    for (al, ln), peps in todo.items():
        peps = sorted(peps)
        for i in range(0, len(peps), batch):
            chunk = peps[i:i + batch]
            ranks = None
            for _ in range(2):
                try:
                    ranks = iedb_batch(chunk, al, ln)
                    break
                except requests.RequestException:
                    time.sleep(5)
            if not ranks:
                continue
            new = pd.DataFrame([{"peptide": p, "allele": al, "percentile_rank": r} for p, r in ranks.items()])
            cache = pd.concat([cache, new], ignore_index=True)
            cache.to_parquet(cache_path, index=False)
            time.sleep(sleep)
    return cache


def load_precomputed():
    fp = path("raw", "binding", "predictions.csv")
    if not fp.exists():
        raise MissingInput("data/raw/binding/predictions.csv missing (columns: peptide, allele, percentile_rank)")
    df = pd.read_csv(fp)
    df["allele"] = df["allele"].str.replace("HLA-", "", regex=False)
    return df[["peptide", "allele", "percentile_rank"]]
