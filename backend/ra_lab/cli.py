import argparse
import importlib
import json
import os
import sys
from .config import load, path
from .errors import MissingInput

INGEST = ["imgt_hla", "iedb", "allele_freq", "gwas", "geo", "trials", "uniprot"]
ANALYSIS = ["quality", "antigens", "binding", "coverage", "structure", "therapy", "validate"]
OUTPUTS = {
    "imgt_hla": ["imgt_hla.parquet"],
    "iedb": ["iedb_epitopes.parquet"],
    "gwas": ["gwas_ra.parquet"],
    "trials": ["trials.parquet"],
    "uniprot": ["antigen_map.parquet"],
}
REQUIRED = ["imgt_hla", "iedb"]


def status():
    cfg = load()
    for name, p in cfg["abs_paths"].items():
        n = len([f for f in p.glob("**/*") if f.is_file() and f.name != ".gitkeep"]) if p.exists() else 0
        print(f"{name}: {n} files")
    for name, meta in cfg["sources"].items():
        print(f"source {name}: {meta['status']}")
    vp = path("results", "validation.json")
    print("validation:", json.loads(vp.read_text())["overall"] if vp.exists() else "not run")


def call(kind, name, fn):
    mod = importlib.import_module(f"ra_lab.{kind}.{name}")
    return getattr(mod, fn)()


def attempt(label, fn):
    try:
        fn()
        print(f"ok   {label}")
        return "ok"
    except MissingInput as e:
        print(f"skip {label}: {e}")
        return "skip"
    except Exception as e:
        print(f"FAIL {label}: {type(e).__name__}: {e}")
        return "fail"


def have(name):
    files = OUTPUTS.get(name)
    return bool(files) and all(path("processed", f).exists() for f in files)


def run_all():
    force = os.environ.get("FORCE_INGEST") == "1"
    fails = 0
    for name in INGEST:
        if have(name) and not force:
            print(f"ok   {name}: using existing processed data")
            continue
        r1 = attempt(f"download {name}", lambda n=name: call("ingest", n, "download"))
        r2 = attempt(f"clean {name}", lambda n=name: call("ingest", n, "clean"))
        fails += [r1, r2].count("fail")
    for name in REQUIRED:
        if not have(name):
            print(f"FAIL required source {name} has no processed data")
            fails += 1
    for name in ANALYSIS:
        fails += attempt(f"analyze {name}", lambda n=name: call("analysis", n, "run")) == "fail"
    from . import export
    fails += attempt("export", export.run) == "fail"
    if fails:
        print(f"{fails} step(s) failed")
        sys.exit(1)


def main():
    p = argparse.ArgumentParser(prog="ra_lab")
    sub = p.add_subparsers(dest="cmd", required=True)
    for c in ("status", "run-all", "export", "demo", "db-push", "db-pull"):
        sub.add_parser(c)
    d = sub.add_parser("download")
    d.add_argument("source", choices=INGEST)
    c = sub.add_parser("clean")
    c.add_argument("source", choices=INGEST)
    a = sub.add_parser("analyze")
    a.add_argument("step", choices=ANALYSIS)
    args = p.parse_args()
    if args.cmd == "status":
        status()
    elif args.cmd == "run-all":
        run_all()
    elif args.cmd == "export":
        from . import export
        print(export.run())
    elif args.cmd == "demo":
        from . import demo
        print(demo.run())
    elif args.cmd == "db-push":
        from . import store
        print(store.push())
    elif args.cmd == "db-pull":
        from . import store
        print(store.pull())
    elif args.cmd == "download":
        call("ingest", args.source, "download")
    elif args.cmd == "clean":
        call("ingest", args.source, "clean")
    elif args.cmd == "analyze":
        call("analysis", args.step, "run")


if __name__ == "__main__":
    main()
