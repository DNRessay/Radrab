import pytest
import requests
from ra_lab.errors import MissingInput
from ra_lab.ingest import base
from ra_lab.config import path


def test_download_first_falls_back(monkeypatch):
    calls = []

    def fake_fetch(url, dest, params=None, headers=None):
        calls.append(url)
        if "bad" in url:
            raise requests.HTTPError("404")
        dest.write_bytes(b"x")
        return "abc"

    monkeypatch.setattr(base, "fetch", fake_fetch)
    dest = path("raw", "t", "f.bin")
    assert base.download_first("t", ["http://bad", "http://good"], dest) == "http://good"
    assert calls == ["http://bad", "http://good"]
    assert dest.exists()


def test_download_first_all_fail_is_missing_input(monkeypatch):
    def fake_fetch(url, dest, params=None, headers=None):
        raise requests.HTTPError("403")

    monkeypatch.setattr(base, "fetch", fake_fetch)
    with pytest.raises(MissingInput) as e:
        base.download_first("t", ["http://a", "http://b"], path("raw", "t", "f.bin"), manual_hint="drop it in by hand")
    assert "drop it in by hand" in str(e.value)


def test_gwas_find_associations(monkeypatch):
    from ra_lab.ingest import gwas
    listing = {
        "http://x/latest/": ['README', 'sub/', 'gwas-catalog-studies.tsv'],
        "http://x/latest/sub/": ['gwas-catalog-associations_ontology-annotated.tsv', 'gwas-catalog-associations.tsv.zip'],
    }
    monkeypatch.setattr(gwas, "list_dir", lambda u: listing[u])
    assert gwas.find_associations("http://x/latest/") == "http://x/latest/sub/gwas-catalog-associations_ontology-annotated.tsv"
    monkeypatch.setattr(gwas, "list_dir", lambda u: ["a.txt"])
    assert gwas.find_associations("http://x/") is None


def test_empty_download_is_failure(monkeypatch):
    def fake_fetch(url, dest, params=None, headers=None):
        dest.write_bytes(b"")
        return "abc"

    monkeypatch.setattr(base, "fetch", fake_fetch)
    with pytest.raises(MissingInput):
        base.download_first("t", ["http://a"], path("raw", "t", "e.bin"))