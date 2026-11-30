import gzip
import io
import re
import pandas as pd
from ..config import load, path
from ..errors import MissingInput
from .base import download_file

SOURCE_ID = "geo"


def series_url(acc):
    return f"https://ftp.ncbi.nlm.nih.gov/geo/series/{acc[:-3]}nnn/{acc}/matrix/{acc}_series_matrix.txt.gz"


def _unquote(cells):
    return [c.strip().strip('"') for c in cells]


def parse_series_matrix(text):
    meta, table, in_table = {}, [], False
    for line in text.splitlines():
        if line.startswith("!series_matrix_table_begin"):
            in_table = True
        elif line.startswith("!series_matrix_table_end"):
            in_table = False
        elif in_table:
            table.append(line)
        elif line.startswith("!Sample_"):
            parts = _unquote(line.split("\t"))
            meta.setdefault(parts[0], []).append(parts[1:])
    if not table:
        raise MissingInput("series matrix has no data table")
    expr = pd.read_csv(io.StringIO("\n".join(table)), sep="\t", index_col=0)
    expr.columns = [str(c).strip('"') for c in expr.columns]
    expr.index = [str(i).strip('"') for i in expr.index]
    gsm = meta.get("!Sample_geo_accession", [list(expr.columns)])[0]
    desc = [" ".join(parts) for parts in zip(*meta.get("!Sample_characteristics_ch1", [[""] * len(gsm)]))]
    titles = meta.get("!Sample_title", [[""] * len(gsm)])[0]
    samples = pd.DataFrame({"sample": gsm, "title": titles, "text": [f"{t} {d}" for t, d in zip(titles, desc)]})
    return samples, expr


def label(samples, case_regex, control_regex):
    def f(t):
        if re.search(control_regex, t, re.I):
            return "control"
        if re.search(case_regex, t, re.I):
            return "case"
        return None
    return samples.assign(group=samples["text"].map(f))


def download():
    datasets = load()["geo"]["datasets"]
    if not datasets:
        raise MissingInput("config.yaml geo.datasets is empty. Add verified accessions with case/control regex.")
    for d in datasets:
        acc = d["accession"]
        dest = path("raw", SOURCE_ID, f"{acc}_series_matrix.txt.gz")
        if not dest.exists():
            download_file(SOURCE_ID, series_url(acc), dest)


def clean():
    datasets = load()["geo"]["datasets"]
    if not datasets:
        raise MissingInput("config.yaml geo.datasets is empty.")
    n = 0
    for d in datasets:
        acc = d["accession"]
        fp = path("raw", SOURCE_ID, f"{acc}_series_matrix.txt.gz")
        if not fp.exists():
            raise MissingInput(f"{fp.name} missing. Run download.")
        with gzip.open(fp, "rt", errors="replace") as f:
            samples, expr = parse_series_matrix(f.read())
        samples = label(samples, d["case_regex"], d["control_regex"])
        pm = path("raw", SOURCE_ID, f"{acc}_probe_map.tsv")
        if pm.exists():
            m = pd.read_csv(pm, sep="\t").dropna().drop_duplicates("ID")
            expr = expr.join(m.set_index("ID")["gene"], how="inner").groupby("gene").mean()
        expr.index = [str(i).upper() for i in expr.index]
        samples["log2"] = bool(d.get("log2", True))
        samples["accession"] = acc
        expr.to_parquet(path("processed", f"geo_{acc}_expr.parquet"))
        samples.to_parquet(path("processed", f"geo_{acc}_samples.parquet"), index=False)
        n += 1
    return n
