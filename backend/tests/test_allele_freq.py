import pandas as pd
import pytest
from ra_lab.config import path
from ra_lab.ingest.allele_freq import locate, clean
from ra_lab.errors import MissingInput


def test_locate(tmp_path, monkeypatch):
    # Test when file doesn't exist
    monkeypatch.setattr('ra_lab.ingest.allele_freq.ROOT', tmp_path)
    assert locate() is None
    
    # Test when file exists in raw directory
    raw_dir = path("raw", "allele_freq")
    raw_dir.mkdir(parents=True, exist_ok=True)
    (raw_dir / "allele_freq.csv").touch()
    assert locate() is not None


def test_clean(tmp_path, monkeypatch):
    # Test missing file
    monkeypatch.setattr('ra_lab.ingest.allele_freq.ROOT', tmp_path)
    with pytest.raises(MissingInput):
        clean()
    
    # Test successful processing
    raw_dir = path("raw", "allele_freq")
    raw_dir.mkdir(parents=True, exist_ok=True)
    fp = raw_dir / "allele_freq.csv"
    pd.DataFrame({
        "population": ["P1", "P1"],
        "allele": ["HLA-DRB1*04:01", "DRB1*0401"],
        "frequency": [0.05, 0.05]
    }).to_csv(fp, index=False)
    
    result = clean()
    assert result == 1
    
    # Verify output
    processed = pd.read_parquet(path("processed", "allele_freq.parquet"))
    assert len(processed) == 1
    assert processed["frequency"].iloc[0] == pytest.approx(0.10)
    
    # Test invalid frequency
    pd.DataFrame({
        "population": ["P1"],
        "allele": ["DRB1*04:01"],
        "frequency": [5.0]
    }).to_csv(fp, index=False)
    
    with pytest.raises(MissingInput):
        clean()