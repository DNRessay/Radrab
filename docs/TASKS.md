# Tasks

Source of truth for project status. Update after every session.

Current phase: 1 (real-data runs). Code for Phases 0-8 exists; most of it has only been tested on synthetic fixtures.

Legend: `[x]` done and tested as stated, `[ ]` open.

## Phase 0: Foundation

- [x] P0-01 Repo skeleton
- [x] P0-02 Config, paths, CLI, HLA normalizer, errors, manifest logging
- [x] P0-03 Test suite on synthetic fixtures (19 tests)
- [x] P0-04 IMGT/HLA download verified on real data
- [ ] P0-05 Verify remaining source URLs and column names on a machine with internet (see DATA_SOURCES.md)

## Phase 1: Data layer

- [x] P1-01 imgt_hla ingest, run on real data (28,171 two-field alleles)
- [x] P1-02 iedb ingest code (synthetic-tested)
- [ ] P1-03 Run iedb ingest on the real export, fix column matching, check RA filter and host filter
- [x] P1-04 allele_freq manual-drop loader (synthetic-tested)
- [ ] P1-05 Obtain allele frequency CSV for as many populations as possible
- [x] P1-06 gwas ingest code (synthetic-tested)
- [ ] P1-07 Run gwas ingest on the real download
- [x] P1-08 geo series-matrix parser, labeller, differential expression (synthetic-tested)
- [ ] P1-09 Pick and verify GEO RA accessions, add to config.yaml (and probe maps if needed)
- [x] P1-10 trials ingest code (synthetic-tested)
- [ ] P1-11 Run trials ingest on the live API
- [x] P1-12 uniprot alias table and accession fetch code
- [ ] P1-13 Review alias table against real IEDB antigen names; run accession fetch
- [x] P1-14 Quality report (`analysis/quality.py`)

## Phase 2: Target and antigen map

- [x] P2-01 Epitope counts per antigen gene
- [x] P2-02 RA vs control expression per GEO dataset (Welch t-test, log2FC)
- [x] P2-03 GWAS gene hits per antigen
- [x] P2-04 Weighted antigen score with renormalised weights
- [ ] P2-05 Run on real data, sanity-check the ranking by hand

## Phase 3: Epitope-HLA binding

- [x] P3-01 Predictor interface: IEDB API client and precomputed CSV loader
- [ ] P3-02 Verify IEDB MHC-II API parameters and output columns, or switch to `precomputed` with NetMHCIIpan output from Colab
- [x] P3-03 Binding long table, matrix, binder flag
- [x] P3-04 Accuracy report vs IEDB labels (AUC)
- [ ] P3-05 Run on real peptides, review accuracy

## Phase 4: Population coverage

- [x] P4-01 Coverage per antigen and population
- [x] P4-02 Greedy antigen sets per population
- [ ] P4-03 Run with real allele frequencies, flag populations with thin data
- [ ] P4-04 MVP definition-of-done check (`MVP.md`)

## Phase 5: Structure modelling

- [x] P5-01 Select top peptide-HLA pairs, write Boltz input YAML
- [ ] P5-02 Trim signal peptide and transmembrane tail from IMGT sequences
- [ ] P5-03 Verify Boltz YAML format and run on Colab GPU
- [ ] P5-04 Compare against PDB structures, record confidence metrics
- [ ] P5-05 Optional: virtual screening (reuse casp-9 / JAK3 work)

## Phase 6: Therapy-design insights

- [x] P6-01 Report generator (top antigens, greedy sets, trial summary, limits)
- [ ] P6-02 Map antigen sets to published designs (DEN-181 peptide/calcitriol liposomes, tolerizing mRNA-LNPs) in the report, with sources
- [ ] P6-03 Review report on real data

## Phase 7: Validation and rigor

- [x] P7-01 Validation checks: normalizer, IMGT alleles, benchmark antigens present for DRB1*04:01, predicted binder fraction, AUC floor
- [x] P7-02 Data snapshot hashes, fixed seed
- [ ] P7-03 Run on real data. The benchmark only means something with real IEDB and real predictions
- [ ] P7-04 Write validation report from the real run

## Phase 8: Packaging

- [x] P8-01 Makefile, Dockerfile, GitLab CI, wrangler.toml
- [x] P8-02 React frontend (Overview, Antigens, Binding heatmap, Coverage chart, Trials, Validation); type-checks and builds
- [ ] P8-03 Visual check in a browser, fix layout issues
- [ ] P8-04 Create Cloudflare Pages project, set CI variables, first deploy
- [ ] P8-05 Final README pass and limitations section
- [ ] P8-06 Open-source release

## Progress Log

- 2026-11-29: Skeleton and docs created.
- 2026-11-29: Implemented Phases 0-8 code, React frontend, CI. Only IMGT/HLA ran on real data (sandbox reached only GitHub and npm). All other sources and the IEDB predictor API are unverified. Next: P0-05, P1-03, P1-05, P1-09.
