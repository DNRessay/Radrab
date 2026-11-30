# Plan

Goal: a dry lab that takes global human RA data to ranked, testable hypotheses. Phases are ordered so GPU and compute time are never spent on unvalidated targets: data, then biology, then binding, then structure.

Estimated scope: about 15 weeks part-time. Phases 0-4 form the MVP (see `MVP.md`) and are useful on their own.

## Phase 0: Foundation (week 1)

- Repo layout, config, DuckDB and parquet storage, logging, CLI skeleton.
- Data manifest with dataset IDs, URLs, versions, download method (`DATA_SOURCES.md`).
- Exit: one command downloads and validates all raw data that has been marked ready.

## Phase 1: Data layer (weeks 2-3)

- Ingest: IEDB epitopes, IPD-IMGT/HLA, allele frequencies, GWAS Catalog, GEO RA datasets, ClinicalTrials.gov.
- Standardize IDs (UniProt, IMGT HLA names, ontology terms).
- Exit: clean tables plus a data-quality report listing coverage gaps by ancestry.

## Phase 2: Target and antigen map (weeks 4-5)

- Rank autoantigens (citrullinated vimentin, collagen II, fibrinogen, enolase and others from IEDB).
- Expression in RA synovium vs healthy (GEO). Link GWAS loci to genes.
- Exit: ranked antigen table with evidence columns for expression, genetics, epitope data.

## Phase 3: Epitope-HLA binding (weeks 6-7)

- Predict peptide binding to HLA-DRB1 alleles with an MHC-II predictor.
- Compare predictions with IEDB measured affinities and report the error.
- Exit: epitope x allele matrix with confidence scores and a predictor accuracy report.

## Phase 4: Population coverage (week 8)

- Combine binding with allele frequencies across ancestries.
- Exit: per-population epitope coverage table, gaps flagged.

## Phase 5: Structure modelling (weeks 9-11)

- Model top peptide-HLA complexes (AlphaFold-Multimer, Boltz, or Chai) on Colab GPU.
- Compare to known PDB structures as a sanity check. Record confidence metrics.
- Optional: small-molecule virtual screening against target proteins, reusing prior casp-9 and JAK3 pipeline work.
- Exit: structures with confidence metrics for the top hits.

## Phase 6: Therapy-design insights (week 12)

- Map results to delivery strategies: which antigen sets cover which populations, using published designs (DEN-181 peptide/calcitriol liposomes, tolerizing mRNA-LNPs) as references.
- Cross-check against ClinicalTrials.gov to see what existing trials already cover.
- Exit: short report of candidate antigen sets and coverage gaps.

## Phase 7: Validation and rigor (ongoing, formalized week 13)

- Benchmark: does the pipeline rediscover known biology, such as DEN-181's collagen II and citrullinated vimentin presentation by HLA-DRB1*04:01 and *01:01?
- Unit tests, fixed seeds, versioned data snapshots.
- Exit: validation report. If known biology is not reproduced, nothing downstream is trusted.

## Phase 8: Packaging (weeks 14-15)

- Reproducible runs (Makefile or Snakemake), Docker, single README.
- React dashboard in `frontend/`, deployed to Cloudflare Pages via GitLab CI.
- Open-source release with a clear limitations section.
- Exit: a third party can clone, run, and reproduce the tables.

## Later (optional)

- LLM summarization layer (Groq) only after the core is validated.
- Share the validation report with labs.

## Risks

| Risk | Mitigation |
|---|---|
| IEDB skewed to European alleles | Report ancestry gaps explicitly |
| GEO platform heterogeneity | Analyze datasets separately first |
| HLA nomenclature mismatches | Normalize in Phase 1, test it |
| Predictor accuracy unknown | Phase 3 error report, Phase 7 benchmark |
| Overclaiming | Hard rule 1 in `AI_CONTEXT.md` |

## Out of scope

- Patient-level treatment recommendation or eligibility tools.
- Anything requiring restricted data (UK Biobank) until access exists.
