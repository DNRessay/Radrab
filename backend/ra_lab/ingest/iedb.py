import re
import zipfile
import pandas as pd
from ..config import load, path
from ..errors import MissingInput
from .. import hla
from .base import download_first, pick

SOURCE_ID = "iedb"
AA = re.compile(r"^[ACDEFGHIKLMNPQRSTVWY]+$")


def download():
    urls = load()["iedb"]["urls"]
    for kind, candidates in urls.items():
        dest = path("raw", SOURCE_ID, f"{kind}_full_v3.zip")
        if dest.exists() and dest.stat().st_size > 0:
            continue
        dest.unlink(missing_ok=True)
        try:
            download_first(
                SOURCE_ID, candidates, dest,
                headers={"Referer": "https://www.iedb.org/database_export_v3.php"},
                manual_hint=f"download {kind}_full_v3.zip from iedb.org/database_export_v3.php in a browser and place it in data/raw/iedb/",
            )
        except MissingInput as e:
            if kind == "tcell":
                raise
            print(f"warning: {kind} download failed, continuing without it: {e}")


def read_export(fp):
    if str(fp).endswith(".zip"):
        with zipfile.ZipFile(fp) as z:
            name = next(n for n in z.namelist() if n.lower().endswith(".csv"))
            with z.open(name) as f:
                df = pd.read_csv(f, header=[0, 1], low_memory=False)
    else:
        df = pd.read_csv(fp, header=[0, 1], low_memory=False)
    df.columns = [f"{a} | {b}" for a, b in df.columns]
    return df


def extract(df, assay_type):
    cols = list(df.columns)
    c_pep = pick(cols, ("epitope", "description"), ("epitope", "name"))
    c_ant = pick(cols, ("epitope", "antigen", "name"), ("antigen", "name"), ("source", "antigen"))
    c_all = pick(cols, ("mhc", "allele", "name"), ("mhc", "allele"))
    c_qual = pick(cols, ("assay", "qualitative"), ("qualitative",))
    c_mod = pick(cols, ("epitope", "modif"), ("modif",))
    c_host = pick(cols, ("host", "name"))
    disease_cols = [c for c in cols if "disease" in c.lower()]
    if c_pep is None or not disease_cols:
        raise MissingInput(
            f"IEDB {assay_type}: cannot find peptide or disease columns. Available: {cols[:60]}"
        )
    mask = pd.Series(False, index=df.index)
    for c in disease_cols:
        mask |= df[c].astype(str).str.contains("rheumatoid arthritis", case=False, na=False)
    if c_host is not None:
        mask &= df[c_host].astype(str).str.contains("homo sapiens", case=False, na=False)
    sub = df[mask]
    out = pd.DataFrame({
        "peptide": sub[c_pep].astype(str).str.strip().str.upper(),
        "antigen": sub[c_ant].astype(str) if c_ant else None,
        "allele_raw": sub[c_all].astype(str) if c_all else None,
        "qualitative": sub[c_qual].astype(str) if c_qual else None,
        "modified": sub[c_mod].notna() if c_mod else False,
    })
    out["assay_type"] = assay_type
    out = out[out["peptide"].map(lambda s: bool(AA.match(s)))]
    out["allele"] = out["allele_raw"].map(hla.normalize) if c_all else None
    return out.reset_index(drop=True)


def clean():
    frames = []
    for kind in ("tcell", "bcell"):
        fp = path("raw", SOURCE_ID, f"{kind}_full_v3.zip")
        if fp.exists() and fp.stat().st_size > 0:
            frames.append(extract(read_export(fp), kind))
    if not frames:
        raise MissingInput("No IEDB exports in data/raw/iedb. Run download or drop tcell_full_v3.zip / bcell_full_v3.zip there.")
    df = pd.concat(frames, ignore_index=True)
    df.to_parquet(path("processed", "iedb_epitopes.parquet"), index=False)
    return len(df)