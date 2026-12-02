import re
import zipfile
import pandas as pd
import requests
from ..config import load, path
from ..errors import MissingInput
from .base import UA, download_first, pick

SOURCE_ID = "gwas"
SPLIT = re.compile(r"\s*[,;]\s*|\s+-\s+")
LISTING = "https://ftp.ebi.ac.uk/pub/databases/gwas/releases/latest/"
HREF = re.compile(r'href="([^"?][^"]*)"')
CHUNK = 200_000


def list_dir(url):
    r = requests.get(url, headers=UA, timeout=60)
    r.raise_for_status()
    return [h for h in HREF.findall(r.text) if not h.startswith(("/", "http", "?", "#"))]


def find_associations(url, depth=1):
    names = list_dir(url)
    hits = [n for n in names if not n.endswith("/") and "association" in n.lower()
            and "stud" not in n.lower() and n.lower().endswith((".tsv", ".txt", ".zip"))]
    if hits:
        hits.sort(key=lambda n: (not n.lower().endswith(".tsv"), "ontology" in n.lower(), len(n)))
        return url + hits[0]
    if depth > 0:
        for d in [n for n in names if n.endswith("/")]:
            found = find_associations(url + d, depth - 1)
            if found:
                return found
    return None


def download():
    dest = path("raw", SOURCE_ID, "associations.tsv")
    if dest.exists() and dest.stat().st_size > 0:
        return
    cfg = load()["gwas"]
    candidates = []
    try:
        found = find_associations(cfg.get("listing_url", LISTING))
        if found:
            candidates.append(found)
    except requests.RequestException:
        pass
    candidates += cfg.get("urls", [])
    tmp = path("raw", SOURCE_ID, "associations.download")
    used = download_first(
        SOURCE_ID, candidates, tmp,
        manual_hint="download the associations TSV from ebi.ac.uk/gwas/docs/file-downloads and save it as data/raw/gwas/associations.tsv",
    )
    if zipfile.is_zipfile(tmp):
        with zipfile.ZipFile(tmp) as z:
            name = next(n for n in z.namelist() if n.lower().endswith((".tsv", ".txt")))
            dest.write_bytes(z.read(name))
        tmp.unlink()
    else:
        tmp.replace(dest)
    return used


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
    regex = load()["gwas"]["trait_regex"]
    parts = [extract(chunk, regex) for chunk in pd.read_csv(fp, sep="\t", chunksize=CHUNK, low_memory=False)]
    out = pd.concat(parts, ignore_index=True)
    out.to_parquet(path("processed", "gwas_ra.parquet"), index=False)
    return len(out)
