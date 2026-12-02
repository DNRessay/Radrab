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


def test_modified_peptides_are_kept():
    f = real_frame()
    extra = f.iloc[[1]].copy()
    extra["Epitope | Name"] = "VVLLVATEGRVRVNSAYQDK + CITR(R10)"
    extra["Epitope | Modifications"] = "Citrullination|CITR"
    extra["Epitope | Molecule Parent"] = "Aggrecan core protein"
    f = pd.concat([f, extra], ignore_index=True)
    out = iedb.extract(f, "tcell")
    row = out[out["peptide"] == "VVLLVATEGRVRVNSAYQDK"].iloc[0]
    assert row["mod_detail"] == "CITR(R10)"
    assert bool(row["modified"]) and bool(row["citrullinated"])
    assert "+" not in "".join(out["peptide"])


def test_human_only_and_new_aliases():
    from ra_lab.ingest.uniprot import antigen_gene
    ep = pd.DataFrame({"peptide": ["AAAAAAAAA", "CCCCCCCCC"], "antigen": ["Vimentin", "Vimentin"],
                       "species": ["Homo sapiens", "Escherichia coli"], "allele": [None, None], "qualitative": ["Positive", "Positive"]})
    assert list(antigens.human_only(ep)["peptide"]) == ["AAAAAAAAA"]
    assert antigen_gene("Protein-arginine deiminase type-4") == "PADI4"
    assert antigen_gene("Stromelysin-1") == "MMP3"
    assert antigen_gene("Chaperonin GroEL 2") is None