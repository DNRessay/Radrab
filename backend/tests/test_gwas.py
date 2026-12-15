import pytest
import pandas as pd
from io import StringIO
from pathlib import Path
from unittest.mock import patch
from ra_lab.ingest.gwas import download, extract, clean
from ra_lab.errors import MissingInput


class MockResponse:
    def __init__(self, text='', status_code=200):
        self.text = text
        self.status_code = status_code
    
    def raise_for_status(self):
        if self.status_code >= 400:
            raise Exception(f"HTTP {self.status_code}")


def test_download_with_existing_file(tmp_path):
    # Setup: create a pre-existing associations file
    raw_dir = tmp_path / "data" / "raw" / "gwas"
    raw_dir.mkdir(parents=True)
    assoc_file = raw_dir / "associations.tsv"
    assoc_file.write_text("disease/trait\tmapped_gene\tp-value\nRheumatoid Arthritis\tHLA-DRB1\t1.0e-10\n")
    
    with patch('ra_lab.ingest.gwas.path', side_effect=lambda *args: 
               tmp_path / "data" / "/".join(args)):
        # Should not raise any exception and should not re-download
        download()


def test_extract_success():
    # Input data with required columns
    input_data = pd.DataFrame({
        'disease/trait': ['Rheumatoid Arthritis', 'Type 1 Diabetes'],
        'mapped_gene': ['HLA-DRB1, PTPN22', 'INS, CTLA4'],
        'p-value': ['1.0e-10', '2.0e-8']
    })
    
    # Test extraction with RA trait regex
    result = extract(input_data, 'rheumatoid.*arthritis|ra($|[^t])')
    
    # Should have 2 genes for RA: HLA-DRB1 and PTPN22
    assert len(result) == 2
    assert set(result['gene']) == {'HLA-DRB1', 'PTPN22'}
    assert result['trait'].iloc[0] == 'Rheumatoid Arthritis'


def test_extract_with_reported_genes():
    # Input data with reported gene column
    input_data = pd.DataFrame({
        'disease/trait': ['Rheumatoid Arthritis'],
        'mapped_gene': ['HLA-DRB1'],
        'reported gene': ['TRAF1'],
        'p-value': ['1.0e-10']
    })
    
    result = extract(input_data, 'rheumatoid.*arthritis|ra($|[^t])')
    
    # Should include both mapped and reported genes
    assert len(result) == 2
    assert set(result['gene']) == {'HLA-DRB1', 'TRAF1'}


def test_extract_no_matching_traits():
    # Input data without matching traits
    input_data = pd.DataFrame({
        'disease/trait': ['Type 1 Diabetes', 'Multiple Sclerosis'],
        'mapped_gene': ['INS, CTLA4', 'HLA-DRB1'],
        'p-value': ['2.0e-8', '3.0e-7']
    })
    
    result = extract(input_data, 'rheumatoid.*arthritis|ra($|[^t])')
    
    # Should be empty
    assert len(result) == 0


def test_extract_missing_required_columns():
    # Input data missing required columns
    input_data = pd.DataFrame({
        'disease/trait': ['Rheumatoid Arthritis'],
        'p-value': ['1.0e-10']
        # Missing 'mapped_gene' column
    })
    
    with pytest.raises(MissingInput, match="GWAS: trait or gene column not found"):
        extract(input_data, 'rheumatoid.*arthritis|ra($|[^t])')


def test_clean_success(tmp_path):
    # Setup: create raw associations file
    raw_dir = tmp_path / "data" / "raw" / "gwas"
    raw_dir.mkdir(parents=True)
    assoc_file = raw_dir / "associations.tsv"
    assoc_content = """disease/trait\tmapped_gene\tp-value
Rheumatoid Arthritis\tHLA-DRB1, PTPN22\t1.0e-10
Rheumatoid Arthritis\tTRAF1\t2.0e-9
Type 1 Diabetes\tINS\t3.0e-8
"""
    assoc_file.write_text(assoc_content)
    
    # Setup: processed directory
    processed_dir = tmp_path / "data" / "processed"
    processed_dir.mkdir(parents=True)
    
    expected_output_file = tmp_path / "data" / "processed" / "gwas_ra.parquet"
    
    with patch('ra_lab.ingest.gwas.path', side_effect=lambda *args: 
               tmp_path / "data" / "/".join(args)), \
         patch('ra_lab.ingest.gwas.load', return_value={'gwas': {'trait_regex': 'rheumatoid.*arthritis|ra($|[^t])'}}):
        result = clean()
        
        # Should process 3 rows (2 for RA, 1 for T1D but filtered out since we're looking for RA)
        # Actually only 2 rows for RA
        assert result == 3  # Total rows processed
        assert expected_output_file.exists()
        
        # Check output content
        df = pd.read_parquet(expected_output_file)
        assert len(df) == 2  # Only RA entries
        assert set(df['gene']) == {'HLA-DRB1', 'PTPN22'}


def test_clean_missing_file(tmp_path):
    # Don't create the associations file
    with patch('ra_lab.ingest.gwas.path', side_effect=lambda *args: 
               tmp_path / "data" / "/".join(args)), \
         patch('ra_lab.ingest.gwas.load', return_value={'gwas': {'trait_regex': 'rheumatoid.*arthritis|ra($|[^t])'}}):
        with pytest.raises(MissingInput, match="data/raw/gwas/associations.tsv missing"):
            clean()