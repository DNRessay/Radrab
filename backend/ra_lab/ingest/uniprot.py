import re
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

# Offline fallback (human, reviewed). Used when rest.uniprot.org is unreachable.
FALLBACK = {
    "ACAN": ("P16112", "Aggrecan core protein"),
    "CAST": ("P20810", "Calpastatin"),
    "CHI3L1": ("P36222", "Chitinase-3-like protein 1"),
    "COL2A1": ("P02458", "Collagen alpha-1(II) chain"),
    "ENO1": ("P06733", "Alpha-enolase"),
    "FBN1": ("P35555", "Fibrillin-1"),
    "FGA": ("P02671", "Fibrinogen alpha chain"),
    "FGB": ("P02675", "Fibrinogen beta chain"),
    "FGG": ("P02679", "Fibrinogen gamma chain"),
    "FLG": ("P20930", "Filaggrin"),
    "FN1": ("P02751", "Fibronectin"),
    "HIST1H2BC": ("P62807", "Histone H2B type 1-C/E/F/G/I"),
    "HNRNPA2B1": ("P22626", "Heterogeneous nuclear ribonucleoproteins A2/B1"),
    "HSPA5": ("P11021", "Endoplasmic reticulum chaperone BiP"),
    "HSPD1": ("P10809", "60 kDa heat shock protein, mitochondrial"),
    "IGHG1": ("P01857", "Immunoglobulin heavy constant gamma 1"),
    "MMP3": ("P08254", "Stromelysin-1"),
    "PADI4": ("Q9UM07", "Protein-arginine deiminase type-4"),
    "SPTAN1": ("Q13813", "Spectrin alpha chain, non-erythrocytic 1"),
    "TNC": ("P24821", "Tenascin"),
    "VIM": ("P08670", "Vimentin"),
}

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


def _lookup(session, gene):
    r = session.get(
        URL,
        params={"query": f"gene_exact:{gene} AND organism_id:9606 AND reviewed:true",
                "fields": "accession,gene_primary,protein_name", "format": "tsv", "size": 1},
        timeout=(8, 30),
    )
    r.raise_for_status()
    lines = r.text.strip().splitlines()
    if len(lines) > 1:
        acc, _, name = (lines[1].split("\t") + ["", "", ""])[:3]
        return acc, name
    return None


def clean():
    genes = sorted({g for g, _ in ALIASES})
    s = requests.Session()
    s.headers.update(UA)
    online = True
    rows, used_fallback = [], 0
    for gene in genes:
        hit = None
        if online:
            try:
                hit = _lookup(s, gene)
            except requests.RequestException as e:
                online = False  # unreachable: stop trying, use fallback for the rest
                print(f"warning: uniprot unreachable ({type(e).__name__}); using built-in accession table")
        if hit is None and gene in FALLBACK:
            hit = FALLBACK[gene]
            used_fallback += 1
        if hit:
            rows.append({"gene": gene, "uniprot": hit[0], "protein_name": hit[1]})
    pd.DataFrame(rows).to_parquet(path("processed", "antigen_map.parquet"), index=False)
    if used_fallback:
        print(f"note: {used_fallback}/{len(genes)} accessions from built-in table")
    return len(rows)