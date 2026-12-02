import json
import pandas as pd
import pytest
from ra_lab import cli, store
from ra_lab.config import path
from ra_lab.errors import MissingInput
from ra_lab.ingest import gwas, allele_freq


def test_requires_database_url(monkeypatch):
    monkeypatch.delenv("DATABASE_URL", raising=False)
    with pytest.raises(MissingInput):
        store.push()


def test_push_pull_roundtrip(monkeypatch, tmp_path):
    monkeypatch.setenv("DATABASE_URL", f"sqlite:///{tmp_path / 'db.sqlite'}")
    pd.DataFrame({"peptide": ["AAA", "BBB"], "allele": ["DRB1*04:01", None], "rank": [1.5, 20.0]}).to_parquet(path("processed", "iedb_epitopes.parquet"), index=False)
    pd.DataFrame({"gene": ["VIM"], "score": [0.5]}).to_parquet(path("results", "antigens.parquet"), index=False)
    pd.DataFrame({"x": [1]}).to_parquet(path("processed", "geo_GSE1_expr.parquet"), index=False)
    path("results", "validation.json").write_text(json.dumps({"overall": "incomplete"}))
    assert store.push() == {"tables": 2, "documents": 1}
    path("processed", "iedb_epitopes.parquet").unlink()
    path("results", "antigens.parquet").unlink()
    path("results", "validation.json").unlink()
    assert store.pull() == {"tables": 2, "documents": 1}
    back = pd.read_parquet(path("processed", "iedb_epitopes.parquet"))
    assert list(back["peptide"]) == ["AAA", "BBB"]
    assert json.loads(path("results", "validation.json").read_text())["overall"] == "incomplete"
    assert store.push() == {"tables": 2, "documents": 1}


def test_gwas_clean_streams_in_chunks(monkeypatch):
    rows = ["DISEASE/TRAIT\tMAPPED_GENE\tREPORTED GENE(S)\tP-VALUE\tSTRONGEST SNP-RISK ALLELE"]
    for i in range(10):
        rows.append(f"Rheumatoid arthritis\tGENE{i}\tNR\t1e-{i + 5}\trs{i}-A")
        rows.append(f"Height\tOTHER{i}\tNR\t0.5\trs9{i}-G")
    path("raw", "gwas", "associations.tsv").write_text("\n".join(rows))
    monkeypatch.setattr(gwas, "CHUNK", 4)
    assert gwas.clean() == 10


def test_allele_freq_reads_committed_inputs(monkeypatch, tmp_path):
    inp = tmp_path / "inputs"
    inp.mkdir()
    pd.DataFrame({"population": ["P"], "allele": ["DRB1*04:01"], "frequency": [0.1]}).to_csv(inp / "allele_freq.csv", index=False)
    monkeypatch.setattr(allele_freq, "ROOT", tmp_path)
    assert allele_freq.clean() == 1


def test_run_all_exits_nonzero_when_required_source_missing(monkeypatch):
    monkeypatch.setattr(cli, "attempt", lambda label, fn: "skip")
    with pytest.raises(SystemExit):
        cli.run_all()


def test_have_and_force(monkeypatch):
    pd.DataFrame({"x": [1]}).to_parquet(path("processed", "imgt_hla.parquet"), index=False)
    assert cli.have("imgt_hla") and not cli.have("iedb")
