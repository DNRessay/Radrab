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