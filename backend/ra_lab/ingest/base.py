import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path
import requests
from ..config import path
from ..errors import MissingInput

UA = {
    "User-Agent": "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0 Safari/537.36",
    "Accept": "*/*",
}


def fetch(url, dest, params=None, headers=None):
    dest = Path(dest)
    dest.parent.mkdir(parents=True, exist_ok=True)
    h = hashlib.sha256()
    with requests.get(url, params=params, headers={**UA, **(headers or {})}, stream=True, timeout=180) as r:
        r.raise_for_status()
        with open(dest, "wb") as f:
            for chunk in r.iter_content(1 << 20):
                f.write(chunk)
                h.update(chunk)
    return h.hexdigest()


def record(source, url, dest, sha256):
    mp = path("raw", "manifest.json")
    data = json.loads(mp.read_text()) if mp.exists() else []
    data.append({
        "source": source,
        "url": url,
        "file": str(Path(dest).name),
        "sha256": sha256,
        "accessed": datetime.now(timezone.utc).isoformat(timespec="seconds"),
    })
    mp.write_text(json.dumps(data, indent=2))


def download_file(source, url, dest, params=None, headers=None):
    sha = fetch(url, dest, params, headers)
    if Path(dest).stat().st_size == 0:
        Path(dest).unlink()
        raise requests.RequestException(f"empty response from {url}")
    record(source, url, dest, sha)
    return sha


def download_first(source, urls, dest, headers=None, manual_hint=""):
    urls = [urls] if isinstance(urls, str) else list(urls)
    errors = []
    for u in urls:
        try:
            download_file(source, u, dest, headers=headers)
            return u
        except requests.RequestException as e:
            errors.append(f"{u} -> {e}")
            Path(dest).unlink(missing_ok=True)
    raise MissingInput("all URLs failed: " + " | ".join(errors) + (" | " + manual_hint if manual_hint else ""))


def pick(columns, *token_sets):
    for tokens in token_sets:
        for c in columns:
            low = str(c).lower()
            if all(t in low for t in tokens):
                return c
    return None