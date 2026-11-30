import gzip
import json
import numpy as np
import pandas as pd
import pytest
from ra_lab import hla, predictors
from ra_lab.config import path
from ra_lab.errors import MissingInput
from ra_lab.ingest import imgt_hla, iedb, gwas, geo, trials, allele_freq
from ra_lab.ingest.uniprot import antigen_gene
from ra_lab.analysis import antigens, binding, coverage, structure


def test_hla_normalize():
    assert hla.normalize("HLA-DRB1*04:01:01:01") == "DRB1*04:01"
    assert hla.normalize("DRB1*0401") == "DRB1*04:01"
    assert hla.normalize("HLA-DR4") is None
    assert hla.normalize("HLA class II") is None
    assert hla.drb1("HLA-DRA*01:01/DRB1*15:01") == "DRB1*15:01"


def test_imgt_parse():
    fa = ">HLA:HLA00685 DRB1*04:01:01:01 266 bp\nMVCLK\nFPGG\n>HLA:HLA15166 DRB1*04:01:01:02 266 bp\nMVCLK\n>HLA:HLA00662 DRA*01:01:01:01 254 bp\nMAIKG\n"
    df = imgt_hla.parse_fasta(fa)
    assert list(df["allele"]) == ["DRB1*04:01", "DRB1*04:01", "DRA*01:01"]
    assert df.iloc[0]["seq"] == "MVCLKFPGG"


def test_antigen_alias():
    assert antigen_gene("Collagen alpha-1(II) chain") == "COL2A1"
    assert antigen_gene("Vimentin") == "VIM"
    assert antigen_gene("Fibrinogen beta chain") == "FGB"
    assert antigen_gene("Spike glycoprotein") is None


def iedb_frame():
    cols = pd.MultiIndex.from_tuples([
        ("Epitope", "Description"), ("Epitope", "Antigen Name"), ("Host", "Name"),
        ("1st in vivo Process", "Disease"), ("MHC Restriction", "Allele Name"), ("Assay", "Qualitative Measure"),
    ])
    rows = [
        ["GEPGPKGEQGPKG", "Collagen alpha-1(II) chain", "Homo sapiens (human)", "rheumatoid arthritis", "HLA-DRB1*04:01", "Positive"],
        ["SAVRARSSVPGVR", "Vimentin", "Homo sapiens (human)", "rheumatoid arthritis", "HLA-DRB1*04:01", "Negative"],
        ["AAAAAAAAA", "Other", "Mus musculus", "rheumatoid arthritis", "H2-IAb", "Positive"],
        ["BADPEPTIDE1", "Other", "Homo sapiens (human)", "healthy", "HLA-DRB1*01:01", "Positive"],
    ]
    return pd.DataFrame(rows, columns=cols)


def test_iedb_extract():
    df = iedb.read_export  # ensure import ok
    f = iedb_frame()
    f.columns = [f"{a} | {b}" for a, b in f.columns]
    out = iedb.extract(f, "tcell")
    assert len(out) == 2
    assert set(out["allele"]) == {"DRB1*04:01"}


def test_iedb_missing_columns():
    with pytest.raises(MissingInput):
        iedb.extract(pd.DataFrame({"a": [1]}), "tcell")


def test_allele_freq(data_dir):
    with pytest.raises(MissingInput):
        allele_freq.clean()
    fp = path("raw", "allele_freq", "allele_freq.csv")
    pd.DataFrame({"population": ["P1", "P1"], "allele": ["HLA-DRB1*04:01", "DRB1*0401"], "frequency": [0.05, 0.05]}).to_csv(fp, index=False)
    assert allele_freq.clean() == 1
    assert pd.read_parquet(path("processed", "allele_freq.parquet"))["frequency"].iloc[0] == pytest.approx(0.10)
    pd.DataFrame({"population": ["P1"], "allele": ["DRB1*04:01"], "frequency": [5.0]}).to_csv(fp, index=False)
    with pytest.raises(MissingInput):
        allele_freq.clean()


def test_gwas_extract():
    df = pd.DataFrame({
        "DISEASE/TRAIT": ["Rheumatoid arthritis", "Height"],
        "MAPPED_GENE": ["HLA-DRB1 - HLA-DQA1", "GENE9"],
        "REPORTED GENE(S)": ["NR", "x"],
        "P-VALUE": [1e-20, 0.1], "STRONGEST SNP-RISK ALLELE": ["rs1-A", "rs2-G"],
        "OR or BETA": [2.0, 0.1], "PUBMEDID": [1, 2],
    })
    out = gwas.extract(df, "rheumatoid arthritis")
    assert set(out["gene"]) == {"HLA-DRB1", "HLA-DQA1"}


SERIES = (
    '!Series_title\t"x"\n!Sample_title\t"RA 1"\t"RA 2"\t"ctl 1"\t"ctl 2"\n'
    '!Sample_geo_accession\t"GSM1"\t"GSM2"\t"GSM3"\t"GSM4"\n'
    '!Sample_characteristics_ch1\t"disease: rheumatoid arthritis"\t"disease: rheumatoid arthritis"\t"disease: healthy"\t"disease: healthy"\n'
    '!series_matrix_table_begin\n"ID_REF"\t"GSM1"\t"GSM2"\t"GSM3"\t"GSM4"\n'
    '"VIM"\t8.0\t8.4\t6.0\t6.2\n"COL2A1"\t5.0\t5.1\t5.0\t5.2\n!series_matrix_table_end\n'
)


def test_geo_parse_and_expression():
    samples, expr = geo.parse_series_matrix(SERIES)
    assert list(expr.index) == ["VIM", "COL2A1"]
    samples = geo.label(samples, "rheumatoid arthritis", "healthy|control")
    assert list(samples["group"]) == ["case", "case", "control", "control"]
    d = antigens.diff_expression(expr, samples, ["VIM", "COL2A1", "NOPE"])
    vim = d[d["gene"] == "VIM"].iloc[0]
    assert vim["log2fc"] == pytest.approx(2.1, abs=0.01)
    assert len(d) == 2


def test_trials_parse():
    s = {"protocolSection": {
        "identificationModule": {"nctId": "NCT1", "briefTitle": "CD19 CAR T in RA"},
        "statusModule": {"overallStatus": "RECRUITING"},
        "designModule": {"phases": ["PHASE1"]},
        "conditionsModule": {"conditions": ["Rheumatoid Arthritis"]},
        "armsInterventionsModule": {"interventions": [{"name": "Autologous CAR T cells"}]}}}
    r = trials.parse_study(s)
    assert r["nct_id"] == "NCT1" and "car_t" in r["categories"]
    assert trials.categorize("peptide liposome with calcitriol") == ["liposome"]


def test_parse_iedb_tsv():
    tsv = "allele\tseq_num\tstart\tend\tlength\tpeptide\trank\nHLA-DRB1*04:01\t1\t1\t15\t15\tAAA\t12.5\nHLA-DRB1*04:01\t1\t2\t16\t15\tBBB\t3.2\n"
    assert predictors.parse_iedb_tsv(tsv) == pytest.approx(3.2)
    assert predictors.parse_iedb_tsv("a\tb\n") is None


def test_auc():
    assert binding.auc([1, 1, 0, 0], [0.9, 0.8, 0.2, 0.1]) == 1.0
    assert binding.auc([1, 0], [0.1, 0.9]) == 0.0
    assert binding.auc([1, 1], [0.1, 0.9]) is None


def test_accuracy_report():
    ep = pd.DataFrame({"peptide": [f"P{i}" for i in range(30)], "allele": ["DRB1*04:01"] * 30,
                       "qualitative": ["Positive"] * 15 + ["Negative"] * 15})
    preds = pd.DataFrame({"peptide": ep["peptide"], "allele": "DRB1*04:01",
                          "percentile_rank": [1.0] * 15 + [40.0] * 15})
    rep = binding.accuracy(ep, preds, ["DRB1*04:01"], 20, 10)
    assert rep["auc"] == 1.0 and rep["sensitivity_at_threshold"] == 1.0


def test_coverage_math():
    f = pd.DataFrame({"allele": ["A", "B"], "frequency": [0.1, 0.2]})
    assert coverage.population_coverage({"A"}, f) == pytest.approx(0.19)
    assert coverage.population_coverage({"A", "B"}, f) == pytest.approx(1 - 0.7 ** 2)
    assert coverage.population_coverage(set(), f) == 0


def test_greedy_sets():
    long = pd.DataFrame({"gene": ["G1", "G2", "G2"], "allele": ["A", "B", "C"], "binder": [True, True, True]})
    af = pd.DataFrame({"population": "P", "region": None, "allele": ["A", "B", "C"], "frequency": [0.1, 0.2, 0.3]})
    s = coverage.greedy_sets(long, af, max_k=2)
    assert list(s["added_gene"]) == ["G2", "G1"]
    assert s["coverage"].is_monotonic_increasing


def test_structure_yaml():
    y = structure.boltz_yaml("AAA", "BBB", "CCC")
    assert "id: C" in y and "sequence: CCC" in y


def test_score_handles_missing_components():
    t = pd.DataFrame({"gene": ["A", "B"], "n_epitopes": [10, 2], "mean_log2fc": [np.nan, np.nan], "n_gwas_hits": [np.nan, np.nan]})
    out = antigens.score(t, {"epitopes": 0.6, "expression": 0.3, "gwas": 0.1})
    assert out.iloc[0]["gene"] == "A"
    assert out.iloc[0]["score_components"] == "epitopes,gwas"
