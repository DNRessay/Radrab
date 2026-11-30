import pytest


@pytest.fixture(autouse=True)
def data_dir(tmp_path, monkeypatch):
    monkeypatch.setenv("RA_LAB_DATA", str(tmp_path))
    return tmp_path
