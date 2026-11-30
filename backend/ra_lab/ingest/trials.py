import json
import pandas as pd
import requests
from ..config import load, path
from ..errors import MissingInput

SOURCE_ID = "trials"
API = "https://clinicaltrials.gov/api/v2/studies"
CATEGORIES = [
    ("car_treg", ["car-treg", "car treg", "chimeric antigen receptor regulatory"]),
    ("car_t", ["car t", "car-t", "chimeric antigen receptor"]),
    ("treg", ["regulatory t cell", "treg"]),
    ("tolerogenic", ["tolerogenic", "tolerizing", "tolerising", "antigen-specific"]),
    ("mrna_lnp", ["mrna", "lipid nanoparticle", "lnp"]),
    ("liposome", ["liposome"]),
    ("dendritic", ["dendritic cell"]),
]


def categorize(text):
    t = text.lower()
    return [c for c, kws in CATEGORIES if any(k in t for k in kws)] or ["other"]


def parse_study(s):
    p = s.get("protocolSection", {})
    ident = p.get("identificationModule", {})
    interventions = [i.get("name", "") for i in p.get("armsInterventionsModule", {}).get("interventions", [])]
    title = ident.get("briefTitle", "")
    text = " ".join([title] + interventions)
    return {
        "nct_id": ident.get("nctId"),
        "title": title,
        "status": p.get("statusModule", {}).get("overallStatus"),
        "phases": ",".join(p.get("designModule", {}).get("phases", [])),
        "conditions": ",".join(p.get("conditionsModule", {}).get("conditions", [])),
        "interventions": "; ".join(interventions),
        "categories": ",".join(categorize(text)),
    }


def download():
    cfg = load()["trials"]
    out = []
    for term in cfg["intervention_terms"]:
        token = None
        for _ in range(10):
            params = {"query.cond": cfg["condition"], "query.intr": term, "pageSize": 100}
            if token:
                params["pageToken"] = token
            r = requests.get(API, params=params, timeout=60)
            r.raise_for_status()
            js = r.json()
            out.extend(js.get("studies", []))
            token = js.get("nextPageToken")
            if not token:
                break
    path("raw", SOURCE_ID, "studies.json").write_text(json.dumps(out))


def clean():
    fp = path("raw", SOURCE_ID, "studies.json")
    if not fp.exists():
        raise MissingInput("data/raw/trials/studies.json missing. Run download.")
    rows = [parse_study(s) for s in json.loads(fp.read_text())]
    df = pd.DataFrame(rows).dropna(subset=["nct_id"]).drop_duplicates("nct_id")
    df.to_parquet(path("processed", "trials.parquet"), index=False)
    return len(df)
