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
