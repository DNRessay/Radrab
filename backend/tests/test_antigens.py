import numpy as np
import pandas as pd
import pytest
from ra_lab.analysis.antigens import human_only, epitope_table, diff_expression, score
from ra_lab.config import path


def test_human_only():
    # Test with species column containing human entries
    df = pd.DataFrame({
        "species": ["Homo sapiens", "Mus musculus", "homo sapiens (human)", None],
        "peptide": ["AAA", "BBB", "CCC", "DDD"]
    })
    result = human_only(df)
    assert len(result) == 2
    assert set(result["peptide"]) == {"AAA", "CCC"}
    
    # Test with no species column
    df_no_species = pd.DataFrame({"peptide": ["AAA", "BBB"]})
    result = human_only(df_no_species)
    pd.testing.assert_frame_equal(result, df_no_species)


def test_epitope_table():
    # Test basic functionality
    df = pd.DataFrame({
        "antigen": ["Collagen alpha-1(II) chain", "Vimentin", "Other"],
        "peptide": ["AAA", "BBB", "CCC"],
        "allele": ["DRB1*04:01", "DRB1*04:01", "HLA-A*01:01"],
        "qualitative": ["Positive", "Negative", "Positive"],
        "species": ["Homo sapiens", "Homo sapiens", "Homo sapiens"]
    })
    result = epitope_table(df)
    assert len(result) == 2
    assert set(result["gene"]) == {"COL2A1", "VIM"}
    
    # Test with citrullinated column
    df["citrullinated"] = [True, False, False]
    result = epitope_table(df)
    assert result[result["gene"] == "COL2A1"]["n_citrullinated"].iloc[0] == 1


def test_diff_expression():
    # Create expression data
    expr = pd.DataFrame({
        "gene": ["GENE1", "GENE2"],
        "sample1": [8.0, 5.0],
        "sample2": [8.4, 5.1],
        "sample3": [6.0, 5.0],
        "sample4": [6.2, 5.2]
    }).set_index("gene")
    
    # Create samples data
    samples = pd.DataFrame({
        "sample": ["sample1", "sample2", "sample3", "sample4"],
        "group": ["case", "case", "control", "control"]
    })
    
    # Test with log2=True
    result = diff_expression(expr, samples, ["GENE1", "GENE2"], log2=True)
    assert len(result) == 2
    assert abs(result[result["gene"] == "GENE1"]["log2fc"].iloc[0] - 2.1) < 0.01
    
    # Test with log2=False
    result = diff_expression(expr, samples, ["GENE1"], log2=False)
    assert len(result) == 1
    
    # Test insufficient samples
    samples_short = pd.DataFrame({
        "sample": ["sample1", "sample3"],
        "group": ["case", "control"]
    })
    result = diff_expression(expr, samples_short, ["GENE1"], log2=True)
    assert len(result) == 0


def test_score():
    # Test scoring with all components
    df = pd.DataFrame({
        "gene": ["GENE1", "GENE2"],
        "n_epitopes": [10, 2],
        "mean_log2fc": [1.5, 0.5],
        "n_gwas_hits": [5, 0]
    })
    weights = {"epitopes": 0.6, "expression": 0.3, "gwas": 0.1}
    result = score(df, weights)
    assert len(result) == 2
    assert result.iloc[0]["gene"] == "GENE1"
    
    # Test scoring with missing components
    df_missing = pd.DataFrame({
        "gene": ["GENE1", "GENE2"],
        "n_epitopes": [10, 2],
        "mean_log2fc": [np.nan, np.nan],
        "n_gwas_hits": [np.nan, np.nan]
    })
    result = score(df_missing, weights)
    assert len(result) == 2
    assert "epitopes" in result.iloc[0]["score_components"]