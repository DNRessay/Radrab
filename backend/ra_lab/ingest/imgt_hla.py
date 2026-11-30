import re
import pandas as pd
from ..config import path
from .. import hla
from .base import download_file

SOURCE_ID = "imgt_hla"
URL = "https://raw.githubusercontent.com/ANHIG/IMGTHLA/Latest/hla_prot.fasta"
HEADER = re.compile(r"^>HLA:(HLA\d+)\s+(\S+)\s+(\d+)\s+bp")


def parse_fasta(text):
    rows, cur = [], None
    for line in text.splitlines():
        if line.startswith(">"):
            m = HEADER.match(line)
            cur = {"hla_id": m.group(1), "allele_full": m.group(2), "seq": []} if m else None
            if cur is not None:
                rows.append(cur)
        elif cur is not None:
            cur["seq"].append(line.strip())
    df = pd.DataFrame(rows)
    if df.empty:
        return pd.DataFrame(columns=["hla_id", "allele_full", "allele", "gene", "seq", "length"])
    df["seq"] = df["seq"].map("".join)
    df["allele"] = df["allele_full"].map(hla.normalize)
    df["gene"] = df["allele_full"].str.split("*").str[0]
    df["length"] = df["seq"].str.len()
    return df.dropna(subset=["allele"])


def download():
    dest = path("raw", SOURCE_ID, "hla_prot.fasta")
    download_file(SOURCE_ID, URL, dest)


def clean():
    src = path("raw", SOURCE_ID, "hla_prot.fasta")
    df = parse_fasta(src.read_text())
    df = df.drop_duplicates("allele", keep="first")
    df.to_parquet(path("processed", "imgt_hla.parquet"), index=False)
    return len(df)


def reference(allele):
    df = pd.read_parquet(path("processed", "imgt_hla.parquet"))
    hit = df[df["allele"] == allele]
    return None if hit.empty else hit.iloc[0]["seq"]
