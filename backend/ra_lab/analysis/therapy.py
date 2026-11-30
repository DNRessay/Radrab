import json
import pandas as pd
from ..config import path
from ..errors import MissingInput
from ..ingest.uniprot import antigen_gene


def trials_summary(tr):
    cats = tr["categories"].str.split(",").explode().value_counts().to_dict()
    tr = tr.assign(antigen_genes=(tr["title"] + " " + tr["interventions"]).map(antigen_gene))
    return {"n_trials": int(len(tr)), "by_category": cats,
            "antigen_targeted_trials": tr.dropna(subset=["antigen_genes"])[["nct_id", "title", "antigen_genes"]].to_dict("records")}


def run():
    ap = path("results", "antigens.parquet")
    if not ap.exists():
        raise MissingInput("antigens.parquet missing; run antigens first")
    ant = pd.read_parquet(ap)
    lines = ["# RA Dry Lab report", "", "Research hypotheses only. No clinical claims.", "",
             "## Top antigens", "", "| gene | epitopes | mean log2FC | GWAS hits | score |", "|---|---|---|---|---|"]
    for r in ant.head(10).itertuples():
        lines.append(f"| {r.gene} | {r.n_epitopes} | {r.mean_log2fc:.2f} | {int(r.n_gwas_hits) if pd.notna(r.n_gwas_hits) else '-'} | {r.score:.2f} |"
                     if pd.notna(r.mean_log2fc) else
                     f"| {r.gene} | {r.n_epitopes} | - | {int(r.n_gwas_hits) if pd.notna(r.n_gwas_hits) else '-'} | {r.score:.2f} |")
    cs = path("results", "candidate_sets.parquet")
    if cs.exists():
        sets = pd.read_parquet(cs)
        final = sets.sort_values("step").groupby(["population", "region"], dropna=False).tail(1)
        lines += ["", "## Greedy antigen sets (max 5) by population", "", "| population | set | coverage |", "|---|---|---|"]
        for r in final.sort_values("coverage").itertuples():
            lines.append(f"| {r.population} | {r.set} | {r.coverage:.2f} |")
    tp = path("processed", "trials.parquet")
    if tp.exists():
        ts = trials_summary(pd.read_parquet(tp))
        path("results", "trials_summary.json").write_text(json.dumps(ts, indent=2))
        lines += ["", "## Trials", "", f"{ts['n_trials']} trials found. Categories: {ts['by_category']}"]
    lines += ["", "## Limits", "",
              "- Binding predictions use unmodified sequences; citrullination is not modelled.",
              "- Coverage assumes Hardy-Weinberg and allele frequencies as supplied.",
              "- Antigen score is a transparent heuristic for prioritisation, not evidence of causality."]
    path("results", "report.md").write_text("\n".join(lines))
    return len(lines)
