import json
import os
import pandas as pd
from sqlalchemy import create_engine, inspect, text
from .config import path
from .errors import MissingInput

KINDS = ("processed", "results")
SKIP_PREFIXES = ("geo_", "binding_matrix")


def engine():
    url = os.environ.get("DATABASE_URL")
    if not url:
        raise MissingInput("DATABASE_URL is not set")
    for old in ("postgres://", "postgresql://"):
        if url.startswith(old):
            url = "postgresql+psycopg2://" + url[len(old):]
            break
    return create_engine(url, pool_pre_ping=True)


def _ensure_kv(eng):
    with eng.begin() as c:
        c.execute(text(
            "CREATE TABLE IF NOT EXISTS kv (name TEXT PRIMARY KEY, value TEXT, updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP)"
        ))


def push():
    eng = engine()
    _ensure_kv(eng)
    tables, docs = 0, 0
    for kind in KINDS:
        folder = path(kind, "x").parent
        for fp in sorted(folder.glob("*.parquet")):
            if fp.stem.startswith(SKIP_PREFIXES):
                continue
            df = pd.read_parquet(fp)
            if df.index.name:
                df = df.reset_index()
            df.to_sql(f"{kind}__{fp.stem}", eng, if_exists="replace", index=False, chunksize=2000, method="multi")
            tables += 1
        if kind == "results":
            for fp in sorted(folder.glob("*.json")):
                with eng.begin() as c:
                    c.execute(text(
                        "INSERT INTO kv (name, value) VALUES (:n, :v) "
                        "ON CONFLICT (name) DO UPDATE SET value = excluded.value, updated_at = CURRENT_TIMESTAMP"
                    ), {"n": fp.name, "v": fp.read_text()})
                docs += 1
    return {"tables": tables, "documents": docs}


def pull():
    eng = engine()
    insp = inspect(eng)
    tables = 0
    for name in insp.get_table_names():
        for kind in KINDS:
            prefix = f"{kind}__"
            if name.startswith(prefix):
                df = pd.read_sql_table(name, eng)
                df.to_parquet(path(kind, name[len(prefix):] + ".parquet"), index=False)
                tables += 1
    docs = 0
    if "kv" in insp.get_table_names():
        with eng.connect() as c:
            for n, v in c.execute(text("SELECT name, value FROM kv")):
                path("results", n).write_text(v)
                docs += 1
    return {"tables": tables, "documents": docs}
