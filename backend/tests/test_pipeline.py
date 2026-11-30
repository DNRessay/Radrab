import json
import numpy as np
import pandas as pd
from ra_lab import cli, demo, export, predictors
from ra_lab.config import path


def seed_processed():
    ep = pd.DataFrame({
        "peptide": ["GEPGPKGEQGPKGEP", "SAVRARSSVPGVRRL", "ENOLASEPEPTIDE1", "COLPEPTIDE00002"],
        "antigen": ["Collagen alpha-1(II) chain", "Vimentin", "Alpha-enolase", "Collagen alpha-1(II) chain"],
        "allele_raw": ["HLA-DRB1*04:01"] * 4, "allele": ["DRB1*04:01"] * 4,
        "qualitative": ["Positive", "Positive", "Negative", "Positive"], "modified": [False, True, False, False],
        "assay_type": "tcell"})
    ep.to_parquet(path("processed", "iedb_epitopes.parquet"), index=False)
    pd.DataFrame({"population": ["P1", "P1", "P2"], "region": ["R1", "R1", "R2"],
                  "allele": ["DRB1*04:01", "DRB1*01:01", "DRB1*04:01"], "frequency": [0.1, 0.05, 0.02],
                  "sample_size": [100, 100, 50]}).to_parquet(path("processed", "allele_freq.parquet"), index=False)
    pd.DataFrame({"hla_id": ["a", "b"], "allele_full": ["DRA*01:01:01:01", "DRB1*04:01:01:01"],
                  "allele": ["DRA*01:01", "DRB1*04:01"], "gene": ["DRA", "DRB1"], "seq": ["AAAA", "BBBB"], "length": [4, 4]}
                 ).to_parquet(path("processed", "imgt_hla.parquet"), index=False)


def fake_predict(pairs, cache_path, sleep=0.5):
    rows = [{"peptide": p, "allele": a, "percentile_rank": 2.0 if p.startswith(("GEP", "SAV", "COL")) else 40.0} for p, a in pairs]
    return pd.DataFrame(rows)


def test_end_to_end(monkeypatch):
    monkeypatch.setattr(predictors, "predict_iedb", fake_predict)
    seed_processed()
    for step in ("quality", "antigens", "binding", "coverage", "structure", "therapy", "validate"):
        cli.call("analysis", step, "run")
    ant = pd.read_parquet(path("results", "antigens.parquet"))
    assert {"COL2A1", "VIM", "ENO1"} <= set(ant["gene"])
    cov = pd.read_parquet(path("results", "coverage.parquet"))
    assert cov["coverage"].between(0, 1).all()
    assert path("results", "structure_jobs", "jobs.json").exists()
    assert "RA Dry Lab report" in path("results", "report.md").read_text()
    val = json.loads(path("results", "validation.json").read_text())
    statuses = {c["name"]: c["status"] for c in val["checks"]}
    assert statuses["iedb_has_COL2A1_DRB1*04:01"] == "pass"
    assert statuses["predicted_binders_COL2A1"] == "pass"
    assert val["overall"] in ("pass", "incomplete")
    meta = export.run()
    assert "antigens" in meta["files"] and meta["synthetic"] is False
    assert path("frontend_data", "binding.json").exists()


def test_run_all_skips_gracefully(capsys):
    cli.attempt("x", lambda: cli.call("analysis", "binding", "run"))
    assert "skip x" in capsys.readouterr().out


def test_demo_marks_synthetic():
    meta = demo.run()
    assert meta["synthetic"] is True
    data = json.loads(path("frontend_data", "antigens.json").read_text())
    assert all(r["gene"].startswith("SYNTH_") for r in data)
