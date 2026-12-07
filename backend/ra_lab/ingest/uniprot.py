import re
import time
import pandas as pd
import requests
from ..config import path
from .base import UA

SOURCE_ID = "uniprot"

ALIASES = [
    ("COL2A1", r"collagen.{0,12}(type\s*)?(ii|2)\b|\bcii\b|collagen alpha-1\(ii\)"),
    ("VIM", r"vimentin"),
    ("FGA", r"fibrinogen.{0,10}alpha"),
    ("FGB", r"fibrinogen.{0,10}beta"),
    ("FGG", r"fibrinogen.{0,10}gamma"),
    ("FGA", r"fibrinogen(?!.{0,10}(beta|gamma))"),
    ("ENO1", r"enolase"),
    ("FLG", r"filaggrin|profilaggrin"),
    ("ACAN", r"aggrecan|cartilage proteoglycan"),
    ("CHI3L1", r"gp-?39|chitinase-3-like"),
    ("HSPA5", r"\bbip\b|78 kda glucose|heat shock 70.*grp78"),
    ("CAST", r"calpastatin"),
    ("FN1", r"fibronectin"),
    ("TNC", r"tenascin"),
    ("HIST1H2BC", r"histone h2b"),
    ("PADI4", r"arginine deiminase type[- ]?4|peptidylarginine deiminase.{0,8}4|\bpadi4\b"),
    ("HSPD1", r"60 kda heat shock protein|\bhsp60\b"),
    ("SPTAN1", r"spectrin alpha chain"),
    ("IGHG1", r"immunoglobulin heavy constant gamma 1"),
    ("HNRNPA2B1", r"heterogeneous nuclear ribonucleoproteins? a2"),
    ("MMP3", r"stromelysin"),
    ("FBN1", r"fibrillin-1"),
]

URL = "https://rest.uniprot.org/uniprotkb/search"


def antigen_gene(name):
    if not isinstance(name, str):
        return None
    for gene, rx in ALIASES:
        if re.search(rx, name, re.I):
            return gene
    return None


def download():
    pass


def _get(session, params, tries=5):
    for i in range(tries):
        try:
            r = session.get(URL, params=params, timeout=60)
            r.raise_for_status()
            return r
        except requests.RequestException:
            if i == tries - 1:
                raise
            time.sleep(2 ** i)


def clean():
    rows = []
    s = requests.Session()
    s.headers.update(UA)
    for gene in sorted({g for g, _ in ALIASES}):
        r = _get(s, {
            "query": f"gene_exact:{gene} AND organism_id:9606 AND reviewed:true",
            "fields": "accession,gene_primary,protein_name",
            "format": "tsv",
            "size": 1,
        })
        lines = r.text.strip().splitlines()
        if len(lines) > 1:
            acc, g, name = (lines[1].split("\t") + ["", "", ""])[:3]
            rows.append({"gene": gene, "uniprot": acc, "protein_name": name})
    pd.DataFrame(rows).to_parquet(path("processed", "antigen_map.parquet"), index=False)
    return len(rows)