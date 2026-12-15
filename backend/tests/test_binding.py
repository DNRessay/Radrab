import numpy as np
import pandas as pd
import pytest
from ra_lab.analysis.binding import auc, pick_peptides, accuracy


def test_auc():
    # Perfect separation
    assert auc([1, 1, 0, 0], [0.9, 0.8, 0.2, 0.1]) == 1.0
    
    # Worst separation
    assert auc([1, 0], [0.1, 0.9]) == 0.0
    
    # No positive or negative cases
    assert auc([1, 1], [0.1, 0.9]) is None
    assert auc([0, 0], [0.1, 0.9]) is None


def test_pick_peptides():
    # Test basic functionality
    df = pd.DataFrame({
        "antigen": ["Collagen alpha-1(II) chain", "Vimentin", "Other"],
        "peptide": ["AAA", "BBB", "CCC"],
        "species": ["Homo sapiens", "Homo sapiens", "Homo sapiens"],
        "modified": [False, False, False]
    })
    cfg = {"binding": {"peptide_min_len": 2, "peptide_max_len": 10, "max_peptides": 100}}
    result = pick_peptides(df, cfg)
    assert len(result) == 2
    assert set(result["gene"]) == {"COL2A1", "VIM"}
    
    # Test length filtering
    df_long = pd.DataFrame({
        "antigen": ["Collagen alpha-1(II) chain"],
        "peptide": ["A" * 20],
        "species": ["Homo sapiens"]
    })
    result = pick_peptides(df_long, cfg)
    assert len(result) == 0


def test_accuracy():
    # Test basic functionality
    ep = pd.DataFrame({
        "peptide": [f"P{i}" for i in range(30)],
        "allele": ["DRB1*04:01"] * 30,
        "qualitative": ["Positive"] * 15 + ["Negative"] * 15,
        "modified": [False] * 30
    })
    preds = pd.DataFrame({
        "peptide": ep["peptide"],
        "allele": "DRB1*04:01",
        "percentile_rank": [1.0] * 15 + [40.0] * 15
    })
    result = accuracy(ep, preds, ["DRB1*04:01"], 20, 10)
    assert result["auc"] == 1.0
    assert result["sensitivity_at_threshold"] == 1.0
    
    # Test insufficient pairs
    result = accuracy(ep, preds, ["DRB1*04:01"], 100, 10)
    assert result["auc"] is None
    assert result["sensitivity_at_threshold"] is None