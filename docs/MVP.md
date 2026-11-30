# MVP

The MVP is Phases 0-4. It is useful without structure modelling.

## MVP deliverables

1. Reproducible download and clean of all MVP data sources.
2. Data-quality report: coverage by ancestry, missing values, source versions.
3. Ranked autoantigen table with evidence columns.
4. Epitope x HLA-DRB1 binding matrix with predictor accuracy against IEDB measured affinities.
5. Per-population epitope coverage table.
6. React dashboard (Cloudflare Pages) that browses tables 3-5, plus the validation status.

## MVP data sources

IEDB, IPD-IMGT/HLA, allele frequencies, at least two GEO RA expression datasets, GWAS Catalog RA associations. ClinicalTrials.gov is post-MVP.

## Definition of done

- `python -m ra_lab.cli run-all` regenerates every MVP table from raw data.
- Tests pass.
- The benchmark check from Phase 7 runs at least once: collagen II and citrullinated vimentin epitopes should show binding to HLA-DRB1*04:01 in the matrix. If they do not, fix before declaring MVP done.
- README states limitations: no clinical claims, ancestry skew.

## Not in the MVP

Structure modelling, virtual screening, LLM layer, UK Biobank, ImmPort. (Trials ingest, Docker and CI code already exist but are not MVP gates.)
