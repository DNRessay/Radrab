import pandas as pd
from ra_lab.ingest import iedb
from ra_lab.analysis import antigens


def real_frame():
    cols = [
        "Epitope | Name", "Epitope | Object Type", "Epitope | Modifications", "Epitope | Molecule Parent",
        "Epitope | Source Molecule", "Epitope | Species", "Host | Name", "1st in vivo Process | Disease",
        "1st in vivo Process | Disease Stage", "2nd in vivo Process | Disease", "Assay | Qualitative Measurement",
        "Antigen Presenting Cell | Name", "MHC Restriction | Name", "MHC Restriction | Class",
    ]
    rows = [
        ["GEPGPKGEQGPKGEP", "Linear peptide", None, "Collagen alpha-1(II) chain", None, "Homo sapiens", "Homo sapiens (human)", "rheumatoid arthritis", "Chronic", None, "Positive", "PBMC", "HLA-DRB1*04:01", "II"],
        ["SAVRARSSVPGVR", "Linear peptide", "Citrullination|MOD:00219", None, "Vimentin", "Homo sapiens", "Homo sapiens (human)", "rheumatoid arthritis", None, None, "Positive", "PBMC", "HLA-DRB1*04:01", "II"],
        ["GLCTLVAML", "Linear peptide", None, "Genome polyprotein", None, "Human gammaherpesvirus 4", "Homo sapiens (human)", "rheumatoid arthritis", None, None, "Positive", "PBMC", None, None],
        ["AAAAAAAAA", "Linear peptide", None, "X", None, "Mus musculus", "Mus musculus C3H/He", "rheumatoid arthritis", None, None, "Positive", "splenocyte", "H2-IAk", "II"],
    ]
    return pd.DataFrame(rows, columns=cols)


def test_extract_real_column_names():
    out = iedb.extract(real_frame(), "tcell")
    assert len(out) == 3
    assert list(out["allele"].iloc[:2]) == ["DRB1*04:01", "DRB1*04:01"]
    assert pd.isna(out["allele"].iloc[2])
    assert list(out["antigen"].iloc[:2]) == ["Collagen alpha-1(II) chain", "Vimentin"]
    assert bool(out["citrullinated"].iloc[1]) and not bool(out["citrullinated"].iloc[0])
    assert "PBMC" not in set(out["antigen"].dropna())


def test_epitope_table_maps_genes():
    out = iedb.extract(real_frame(), "tcell")
    t = antigens.epitope_table(out)
    assert set(t["gene"]) == {"COL2A1", "VIM"}