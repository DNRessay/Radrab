import pandas as pd
import pytest
from ra_lab import predictors
from ra_lab.config import path

TSV = (
    "allele\tseq_num\tstart\tend\tlength\tcore_peptide\tpeptide\tscore\trank\n"
    "HLA-DRB1*04:01\t1\t1\t15\t15\tFKGEQGPKG\tAGFKGEQGPKGEPGP\t0.67\t1.6\n"
    "HLA-DRB1*04:01\t1\t2\t16\t15\tKGEQGPKGE\tGFKGEQGPKGEPGPA\t0.50\t5.0\n"
    "HLA-DRB1*04:01\t2\t1\t15\t15\tAAAAAAAAA\tAAAAAAAAAAAAAAA\t0.01\t60.0\n"
)


def test_parse_batch_takes_best_window_and_maps_sequences():
    r = predictors.parse_batch(TSV, ["PEPA", "PEPB", "PEPC"])
    assert r == {"PEPA": 1.6, "PEPB": 60.0}


def test_parse_batch_bad_output():
    assert predictors.parse_batch("error message\n", ["X"]) == {}


def test_effective_length():
    assert predictors.effective_length("A" * 20) == 15
    assert predictors.effective_length("A" * 12) == 12


def test_predict_iedb_batches_and_resumes(monkeypatch):
    calls = []

    def fake(chunk, allele, length, method="recommended"):
        calls.append((tuple(chunk), allele, length))
        return {p: 2.0 for p in chunk}

    monkeypatch.setattr(predictors, "iedb_batch", fake)
    monkeypatch.setattr(predictors.time, "sleep", lambda s: None)
    cache = path("processed", "c.parquet")
    peps = [("A" * 15 + str(i), "DRB1*04:01") for i in range(5)] + [("B" * 12, "DRB1*04:01")]
    out = predictors.predict_iedb(peps, cache, batch=3)
    assert len(out) == 6
    assert len(calls) == 3
    assert {c[2] for c in calls} == {15, 12}
    calls.clear()
    predictors.predict_iedb(peps, cache, batch=3)
    assert calls == []


def test_predict_iedb_survives_failures(monkeypatch):
    import requests

    def boom(*a, **k):
        raise requests.ConnectionError("down")

    monkeypatch.setattr(predictors, "iedb_batch", boom)
    monkeypatch.setattr(predictors.time, "sleep", lambda s: None)
    out = predictors.predict_iedb([("A" * 15, "DRB1*04:01")], path("processed", "c2.parquet"))
    assert len(out) == 0