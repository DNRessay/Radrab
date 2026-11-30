# AI Context

Read this file first in every session. Then read `TASKS.md`, then the doc for the current phase in `PLAN.md`.

## What this project is

A dry lab for rheumatoid arthritis (RA). It ingests public human RA data worldwide, maps autoantigens and HLA-DRB1 epitope binding, estimates population coverage, optionally models structures, and produces ranked hypotheses with evidence. The end product is a reproducible pipeline and a results report that wet labs can use.

## Hard rules

1. No clinical claims. Never state or imply the output tells a patient what treatment to take or whether they are eligible for anything. Outputs are research hypotheses.
2. Validate before trusting. Phase 7 benchmarks (does the pipeline rediscover known RA biology, e.g. collagen II and citrullinated vimentin presented by HLA-DRB1*04:01) gate anything downstream.
3. Do not invent datasets, paper names, accession IDs, or tool names. If a source cannot be verified, mark it `UNVERIFIED` in `DATA_SOURCES.md` and say so.
4. Every dataset is versioned: record source URL, access date, and version or checksum in `DATA_SOURCES.md`.
5. Do not put data files in git. `backend/data/*` is ignored except `.gitkeep`.
6. Human only. Filter to human data. Keep ancestry labels exactly as the source gives them.

## Session protocol

1. Read `TASKS.md`. Find the first unchecked task in the current phase.
2. Do the work.
3. Update `TASKS.md`: check off finished tasks, add new tasks discovered, append one line to the Progress Log with the date and what changed.
4. Add a `DECISIONS.md` entry for any non-trivial choice (tool, schema, scope change).
5. Update `DATA_SOURCES.md` if any dataset status changed.
6. If the phase exit criteria in `PLAN.md` are met, move "Current phase" in `TASKS.md` forward.

If the project is half done and the state is unclear: trust `TASKS.md` over memory, run `python -m ra_lab.cli status` in `backend/`, and check which files exist in `backend/data/processed/`.

## Conventions

- Python by default. pandas, pyarrow, scipy, requests, pyyaml.
- Storage: raw files in `backend/data/raw/`, cleaned parquet in `backend/data/processed/`, outputs in `backend/data/results/`. Frontend reads JSON exported to `frontend/public/data/`.
- Frontend: React + Vite + TypeScript on Cloudflare Pages. Static only, no API server.
- Tests use synthetic fixtures via env `RA_LAB_DATA` and never touch the network. Never present synthetic output as a result.
- One module per data source in `backend/ra_lab/ingest/`. One module per analysis step in `backend/ra_lab/analysis/`.
- Identifiers: UniProt accessions for proteins, IPD-IMGT/HLA nomenclature for HLA alleles. Mismatched HLA naming is the most likely source of bugs, so normalize early.
- Minimal inline comments, only where necessary. No docstrings unless asked.
- Heavy compute (bulk downloads, structure prediction, large binding runs) is designed to run on Google Colab. Keep scripts runnable from a plain CLI so Colab can call them.
- One README only (root). Do not create extra README files. Documentation goes in `docs/`.

## Working with the owner

- Direct answers, no filler, no long explanations unless asked.
- Make best-practice decisions yourself instead of presenting option lists. Log them in `DECISIONS.md`.
- Deliver complete files, not partial diffs.
- After the initial skeleton, only share the files that changed, and state which project and filename. Do not re-send a full zip unless asked for it by name.
- Primary work happens on a phone (Termux, Google Colab) and a modest PC. Avoid heavy local dependencies.

## Current honesty status

Only IMGT/HLA has been run on real data. IEDB, GWAS, GEO, ClinicalTrials.gov, UniProt and the IEDB MHC-II API are code-written and unit-tested on synthetic fixtures; their URLs and column names are unverified. See `DATA_SOURCES.md`. Do not claim a result until `validation.json` overall is `pass` on real data.

## Known limitations to keep visible

- IEDB RA data skews toward European-ancestry HLA alleles. Ancestry coverage gaps are expected and must be reported, not hidden.
- GEO datasets use different platforms and are not directly comparable. Analyze separately before combining.
- Public data has no patient-level link between HLA and tolerogenic therapy response. Trials are tiny (the DEN-181 phase I had 17 patients). Do not build or claim a treatment-response predictor.
