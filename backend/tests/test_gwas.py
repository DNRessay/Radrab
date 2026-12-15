import pandas as pd
import pytest
from ra_lab.ingest.gwas import extract


def test_extract():
    # Test basic extraction
    df = pd.DataFrame({
        "DISEASE/TRAIT": ["Rheumatoid arthritis", "Height"],
        "MAPPED_GENE": ["HLA-DRB1 - HLA-DQA1", "GENE9"],
        "REPORTED GENE(S)": ["NR", "x"],
        "P-VALUE": [1e-20, 0.1],
        "STRONGEST SNP-RISK ALLELE": ["rs1-A", "rs2-G"],
        "OR or BETA": [2.0, 0.1],
        "PUBMEDID": [1, 2]
    })
    
    result = extract(df, "rheumatoid arthritis")
    assert len(result) == 2
    assert set(result["gene"]) == {"HLA-DRB1", "HLA-DQA1"}
    
    # Test missing required columns
    df_missing = pd.DataFrame({"DISEASE/TRAIT": ["Rheumatoid arthritis"]})
    with pytest.raises(Exception):  # Will fail due to missing columns
        extract(df_missing, "rheumatoid arthritis")