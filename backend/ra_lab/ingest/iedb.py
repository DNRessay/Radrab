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


def find(cols, names, *token_sets):
    for n in names:
        if n in cols:
            return n
    return pick(cols, *token_sets)


def extract(df, assay_type):
    cols = list(df.columns)
    c_pep = find(cols, ["Epitope | Name"], ("epitope", "description"), ("epitope", "name"))
    c_par = find(cols, ["Epitope | Molecule Parent"], ("epitope", "molecule parent"), ("epitope", "antigen", "name"))
    c_src = find(cols, ["Epitope | Source Molecule"], ("epitope", "source molecule"))
    c_asy = find(cols, ["Assay Antigen | Molecule Parent"], ("assay antigen", "molecule parent"))
    c_all = find(cols, ["MHC Restriction | Name"], ("mhc restriction", "name"), ("mhc", "allele"))
    c_cls = find(cols, ["MHC Restriction | Class"], ("mhc restriction", "class"))
    c_qual = find(cols, ["Assay | Qualitative Measurement"], ("assay", "qualitative"))
    c_mod = find(cols, ["Epitope | Modifications"], ("epitope", "modifications"), ("epitope", "modif"))
    c_spc = find(cols, ["Epitope | Species"], ("epitope", "species"))
    c_host = find(cols, ["Host | Name"], ("host", "name"))
    disease_cols = [c for c in cols if "disease" in c.lower() and "stage" not in c.lower() and "iri" not in c.lower()]
    if c_pep is None or not disease_cols:
        raise MissingInput(
            f"IEDB {assay_type}: cannot find peptide or disease columns. Available: {cols[:80]}"
        )
    mask = pd.Series(False, index=df.index)
    for c in disease_cols:
        mask |= df[c].astype(str).str.contains("rheumatoid arthritis", case=False, na=False)
    if c_host is not None:
        mask &= df[c_host].astype(str).str.contains("homo sapiens", case=False, na=False)
    sub = df[mask]
    antigen = None
    for c in (c_par, c_src, c_asy):
        if c is not None:
            antigen = sub[c] if antigen is None else antigen.fillna(sub[c])
    mods = sub[c_mod] if c_mod else pd.Series(None, index=sub.index, dtype=object)
    parsed = sub[c_pep].astype(str).str.strip().str.upper().str.extract(r"^([A-Z]+)(?:\s*\+\s*(.+))?$")
    detail = parsed[1]
    out = pd.DataFrame({
        "peptide": parsed[0],
        "mod_detail": detail,
        "antigen": antigen,
        "species": sub[c_spc] if c_spc else None,
        "allele_raw": sub[c_all] if c_all else None,
        "mhc_class": sub[c_cls] if c_cls else None,
        "qualitative": sub[c_qual] if c_qual else None,
        "modified": mods.notna() | detail.notna(),
        "citrullinated": mods.astype(str).str.contains("citrull|deimin", case=False, na=False)
        | detail.astype(str).str.contains("CITR", na=False),
    })
    out["assay_type"] = assay_type
    out = out[out["peptide"].map(lambda s: isinstance(s, str) and bool(AA.match(s)))]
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