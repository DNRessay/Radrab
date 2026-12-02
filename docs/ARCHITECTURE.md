# Architecture

```
ra-dry-lab/
├── README.md  Makefile  .gitlab-ci.yml  .gitignore
├── backend/
│   ├── config.yaml            all tunables: sources, alleles, thresholds, weights
│   ├── requirements.txt  Dockerfile
│   ├── ra_lab/
│   │   ├── cli.py             status, download, clean, analyze, export, demo, run-all
│   │   ├── config.py          paths (override base dir with env RA_LAB_DATA, used by tests)
│   │   ├── hla.py             HLA name normalizer (IPD-IMGT/HLA 2-field)
│   │   ├── predictors.py      IEDB MHC-II API client + precomputed-CSV loader
│   │   ├── errors.py          MissingInput (a skip, not a crash)
│   │   ├── export.py          results -> ../frontend/public/data/*.json
│   │   ├── demo.py            SYNTHETIC data for UI preview only
│   │   ├── ingest/            imgt_hla, iedb, allele_freq, gwas, geo, trials, uniprot, base
│   │   └── analysis/          quality, antigens, binding, coverage, structure, therapy, validate
│   ├── data/{raw,processed,results}/   git-ignored
│   └── tests/
├── frontend/                  Vite + React + TypeScript + Recharts
│   ├── src/                   App, api, components (DataTable, Heatmap, CoverageChart)
│   ├── public/data/           exported JSON, committed so Cloudflare Pages can serve it
│   └── wrangler.toml
└── docs/
```

## Data flow

raw download -> clean to parquet (processed) -> analysis -> results (parquet/json/md) -> export JSON -> React reads `/data/*.json` statically.

No API server. The frontend is fully static.

## Pipeline order (`run-all`)

ingest: imgt_hla, iedb, allele_freq, gwas, geo, trials, uniprot. Analysis: quality, antigens, binding, coverage, structure, therapy, validate. Then export. Any step missing its input prints `skip` and the run continues.

## Key methods

- Antigen score: weighted rank-percentile of epitope count, mean RA-vs-control log2FC (GEO), GWAS hit flag. Weights in config. Missing components are dropped and weights renormalised. A prioritisation heuristic only.
- Binding: percentile rank per peptide x DRB1 allele (lower is stronger). Binder = rank <= threshold (default 10). Accuracy = AUC vs IEDB positive/negative assay labels.
- Coverage: for a population, p = sum of frequencies of binder alleles, coverage = 1 - (1 - p)^2 (Hardy-Weinberg).
- Structure: writes Boltz input YAML (DRA*01:01 + DRB1 allele + peptide) to `results/structure_jobs/`. Prediction itself runs on Colab GPU.

## Conventions

- HLA alleles: IPD-IMGT/HLA, 2-field (`DRB1*04:01`). Proteins: UniProt / gene symbol.
- Tests run on synthetic fixtures and never touch the network.
- Fixed seed in `config.yaml`. Data snapshot hashes in `results/snapshot.json`.
- Heavy steps must be runnable from the CLI so Colab can call them.

## Colab usage (structure step)

1. Clone the repo in Colab, `pip install -r backend/requirements.txt`, run through `analyze structure`.
2. Install a structure predictor (Boltz, Chai, or AlphaFold-Multimer) and run it on each YAML. The Boltz YAML format and CLI are UNVERIFIED here, check the current Boltz docs.
3. Known gap: IMGT sequences include the signal peptide and the extracellular/transmembrane tail. Trim to the extracellular domain before prediction. Not implemented.

## Persistence and CI (added 2026-12-02)

- `ra_lab/store.py` copies processed and results tables to Neon Postgres (`processed__<name>`, `results__<name>`, plus a `kv` table for JSON results). `DATABASE_URL` selects the database. geo expression tables and the binding matrix are not stored.
- `.github/workflows/`: `ci.yml` (tests and build), `pipeline.yml` (manual full run, commits exported JSON, calls deploy), `deploy.yml` (Cloudflare Pages).
- `backend/inputs/` holds manual, committed inputs such as `allele_freq.csv`.
