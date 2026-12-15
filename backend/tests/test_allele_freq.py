import pytest
import pandas as pd
from pathlib import Path
from unittest.mock import patch, mock_open
from ra_lab.ingest.allele_freq import locate, download, clean
from ra_lab.errors import MissingInput


def test_locate_with_inputs_file(tmp_path):
    # Setup
    inputs_dir = tmp_path / "inputs"
    inputs_dir.mkdir()
    allele_freq_file = inputs_dir / "allele_freq.csv"
    allele_freq_file.write_text("population,allele,frequency\nTestPop,A*01:01,0.1\n")
    
    with patch('ra_lab.ingest.allele_freq.ROOT', tmp_path):
        result = locate()
        assert result == allele_freq_file


def test_locate_with_raw_file(tmp_path):
    # Setup
    raw_dir = tmp_path / "data" / "raw" / "allele_freq"
    raw_dir.mkdir(parents=True)
    allele_freq_file = raw_dir / "allele_freq.csv"
    allele_freq_file.write_text("population,allele,frequency\nTestPop,A*01:01,0.1\n")
    
    with patch('ra_lab.ingest.allele_freq.ROOT', tmp_path):
        result = locate()
        assert result == allele_freq_file


def test_locate_returns_none_when_no_file():
    with patch('ra_lab.ingest.allele_freq.ROOT', Path('/nonexistent')):
        result = locate()
        assert result is None


def test_download_success(tmp_path):
    # Setup
    inputs_dir = tmp_path / "inputs"
    inputs_dir.mkdir()
    allele_freq_file = inputs_dir / "allele_freq.csv"
    allele_freq_file.write_text("population,allele,frequency\nTestPop,A*01:01,0.1\n")
    
    with patch('ra_lab.ingest.allele_freq.ROOT', tmp_path):
        # Should not raise any exception
        download()


def test_download_raises_missing_input():
    with patch('ra_lab.ingest.allele_freq.ROOT', Path('/nonexistent')):
        with pytest.raises(MissingInput):
            download()


def test_clean_success(tmp_path):
    # Setup
    raw_dir = tmp_path / "data" / "raw" / "allele_freq"
    raw_dir.mkdir(parents=True)
    allele_freq_file = raw_dir / "allele_freq.csv"
    allele_freq_content = "population,allele,frequency\nTestPop,A*01:01,0.1\nTestPop,A*02:01,0.2\n"
    allele_freq_file.write_text(allele_freq_content)
    
    processed_dir = tmp_path / "data" / "processed"
    processed_dir.mkdir(parents=True)
    
    expected_output_file = tmp_path / "data" / "processed" / "allele_freq.parquet"
    
    with patch('ra_lab.ingest.allele_freq.ROOT', tmp_path), \
         patch('ra_lab.ingest.allele_freq.path', side_effect=lambda *args: 
               tmp_path / "data" / "/".join(args)):
        result = clean()
        assert result == 2
        assert expected_output_file.exists()
        
        # Check output content
        df = pd.read_parquet(expected_output_file)
        assert len(df) == 2
        assert set(df['allele'].tolist()) == {'A*01:01', 'A*02:01'}
        assert set(df['population'].tolist()) == {'TestPop'}


def test_clean_missing_columns(tmp_path):
    # Setup
    raw_dir = tmp_path / "data" / "raw" / "allele_freq"
    raw_dir.mkdir(parents=True)
    allele_freq_file = raw_dir / "allele_freq.csv"
    # Missing required 'frequency' column
    allele_freq_content = "population,allele\nTestPop,A*01:01\n"
    allele_freq_file.write_text(allele_freq_content)
    
    with patch('ra_lab.ingest.allele_freq.ROOT', tmp_path), \
         patch('ra_lab.ingest.allele_freq.path', side_effect=lambda *args: 
               tmp_path / "data" / "/".join(args)):
        with pytest.raises(MissingInput, match="allele_freq.csv missing columns.*frequency.*"):
            clean()


def test_clean_invalid_frequency(tmp_path):
    # Setup
    raw_dir = tmp_path / "data" / "raw" / "allele_freq"
    raw_dir.mkdir(parents=True)
    allele_freq_file = raw_dir / "allele_freq.csv"
    # Invalid frequency (>1)
    allele_freq_content = "population,allele,frequency\nTestPop,A*01:01,1.5\n"
    allele_freq_file.write_text(allele_freq_content)
    
    with patch('ra_lab.ingest.allele_freq.ROOT', tmp_path), \
         patch('ra_lab.ingest.allele_freq.path', side_effect=lambda *args: 
               tmp_path / "data" / "/".join(args)):
        with pytest.raises(MissingInput, match="frequency must be between 0 and 1"):
            clean()
