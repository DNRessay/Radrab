# Decisions

Format: date, decision, reason. Newest at the bottom.

- 2026-11-29: No AlphaFold or LLM in phase 1. Reason: the first question (which RA epitopes bind which HLA-DRB1 alleles) is sequence-based, and dedicated MHC-II predictors are the standard and cheaper. Structure modelling moves to Phase 5, optional until binding results show interesting hits.
- 2026-11-29: Scope is global human RA data, not South Africa only. Reason: removes the risk of sparse SA data. SA is analyzed as one population among many if data exists.
- 2026-11-29: Storage is parquet plus DuckDB, no server database. Reason: simple, portable, works on Colab and phone.
- 2026-11-29: Frontend is a Streamlit viewer that reads result files directly. Reason: minimal moving parts, no API layer needed for a dry lab.
- 2026-11-29: Phase 7 validation is mandatory. Reason: without a benchmark against known biology, outputs are unverifiable.
- 2026-11-29: No clinical claims, no patient eligibility or treatment-response predictor. Reason: public data has no patient-level link between HLA and tolerogenic therapy response, and trials are very small.
- 2026-11-29: Frontend is React (Vite + TypeScript + Recharts) on Cloudflare Pages, replacing Streamlit. Reason: owner's stack and hosting choice. The site is fully static and reads exported JSON from `frontend/public/data/`.
- 2026-11-29: Backend exports results to JSON for the frontend, no API server. Reason: static hosting, no moving parts.
- 2026-11-29: allele_freq is a manual CSV drop. Reason: no stable bulk API for allelefrequencies.net is known; fabricating a scraper would be unverifiable.
- 2026-11-29: Parsers for IEDB, GWAS Catalog, and ClinicalTrials.gov use token-based column matching and fail loudly listing available columns. Reason: column names could not be verified without internet access to those sources.
- 2026-11-29: Binding predictor is pluggable: IEDB MHC-II API or a precomputed CSV (e.g. NetMHCIIpan run on Colab). Reason: API parameters are unverified and local predictors may be needed for scale.
- 2026-11-29: Synthetic demo data exists only to preview the UI, uses `SYNTH_` labels, and sets `synthetic: true` so the UI shows a red banner. Reason: never let placeholder numbers pass as results.
- 2026-11-29: Validation overall status is `pass`, `incomplete` (checks skipped) or `fail`, and the UI warns unless it is `pass`. Reason: results are untrusted until the benchmark runs on real data.
- 2026-11-29: DuckDB dropped from the backend. Reason: parquet plus pandas covered every step, so it was an unused dependency. Supersedes the earlier parquet-plus-DuckDB decision.
- 2026-12-02: Persistence is Neon Postgres (`store.py`, `db-pull` / `db-push`), not Google Drive. Reason: survives restarts, free tier does not expire, and the IEDB prediction cache resumes across runs. Raw downloads are never stored; processed tables and results are.
- 2026-12-02: The pipeline runs on GitHub Actions (manual dispatch), not Colab. Reason: Colab sessions can be interrupted. `run-all` now exits non-zero on any failure or when IEDB or IMGT data is missing, so a broken run is visible.
- 2026-12-02: A source whose processed table already exists (restored from the database) is skipped unless `FORCE_INGEST=1` (workflow input refresh_data). Reason: avoids re-downloading the 600 MB GWAS file and the IEDB export every run.
- 2026-12-02: IEDB predictions are sent in batches of 50 peptides per request. Reason: one call took about 2 seconds, and about 2,400 single calls would take over an hour.
- 2026-12-02: Manual inputs go in `backend/inputs/` and are committed (allele_freq.csv). Reason: Actions runners have no persistent disk.
- 2026-12-02: The GitLab CI file is removed. Reason: this repo is on GitHub.
