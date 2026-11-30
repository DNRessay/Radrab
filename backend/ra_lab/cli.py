import argparse
import importlib
import json
from .config import load, path
from .errors import MissingInput

INGEST = ["imgt_hla", "iedb", "allele_freq", "gwas", "geo", "trials", "uniprot"]
ANALYSIS = ["quality", "antigens", "binding", "coverage", "structure", "therapy", "validate"]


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
        return True
    except MissingInput as e:
        print(f"skip {label}: {e}")
    except Exception as e:
        print(f"FAIL {label}: {type(e).__name__}: {e}")
    return False


def run_all():
    for name in INGEST:
        if attempt(f"download {name}", lambda n=name: call("ingest", n, "download")):
            attempt(f"clean {name}", lambda n=name: call("ingest", n, "clean"))
        else:
            attempt(f"clean {name}", lambda n=name: call("ingest", n, "clean"))
    for name in ANALYSIS:
        attempt(f"analyze {name}", lambda n=name: call("analysis", n, "run"))
    from . import export
    attempt("export", export.run)


def main():
    p = argparse.ArgumentParser(prog="ra_lab")
    sub = p.add_subparsers(dest="cmd", required=True)
    for c in ("status", "run-all", "export", "demo"):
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
    elif args.cmd == "download":
        call("ingest", args.source, "download")
    elif args.cmd == "clean":
        call("ingest", args.source, "clean")
    elif args.cmd == "analyze":
        call("analysis", args.step, "run")


if __name__ == "__main__":
    main()
