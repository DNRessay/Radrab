import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path
import requests
from ..config import path


def fetch(url, dest, params=None):
    dest = Path(dest)
    dest.parent.mkdir(parents=True, exist_ok=True)
    h = hashlib.sha256()
    with requests.get(url, params=params, stream=True, timeout=180) as r:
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


def download_file(source, url, dest, params=None):
    sha = fetch(url, dest, params)
    record(source, url, dest, sha)
    return sha


def pick(columns, *token_sets):
    for tokens in token_sets:
        for c in columns:
            low = str(c).lower()
            if all(t in low for t in tokens):
                return c
    return None
