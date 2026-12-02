# Data Sources

Status values: `VERIFIED_REAL_DATA` (run end to end on the real source), `CODE_WRITTEN_UNTESTED` (parser unit-tested on synthetic fixtures only, URL and column names NOT verified against the live source), `MANUAL_DROP`, `NEEDS_ACCESSIONS`, `OUT_OF_SCOPE`.

The build environment could only reach GitHub and npm, so only IMGT/HLA has been run on real data. On the first real run of every other source: check the URL, check column names, update this table.

| ID | Source | What | Access in code | Status |
|---|---|---|---|---|
| imgt_hla | IPD-IMGT/HLA on GitHub (ANHIG/IMGTHLA) | HLA protein sequences | `raw.githubusercontent.com/.../Latest/hla_prot.fasta`, parsed into 28,171 two-field alleles | VERIFIED_REAL_DATA |
| iedb | IEDB bulk export | Human RA T-cell and B-cell epitope assays | `downloader.php?file_name=doc/{tcell,bcell}_full_v3.zip`. Two-row CSV header, column matching is token-based and fails loudly listing columns | CODE_WRITTEN_UNTESTED |
| allele_freq | allelefrequencies.net or similar | HLA allele frequencies by population | Manual CSV drop at `backend/data/raw/allele_freq/allele_freq.csv` (population, allele, frequency 0-1, optional region, sample_size) | MANUAL_DROP |
| gwas | GWAS Catalog | RA associations | `ebi.ac.uk/gwas/api/search/downloads/alternative` TSV, trait regex filter | CODE_WRITTEN_UNTESTED |
| geo | NCBI GEO series matrix | RA vs control expression | `ftp.ncbi.nlm.nih.gov/geo/series/GSEnnn/.../matrix/`. Datasets listed in `config.yaml geo.datasets`, currently empty | NEEDS_ACCESSIONS |
| trials | ClinicalTrials.gov API v2 | RA cell therapy and tolerance trials | `/api/v2/studies` with `query.cond` and `query.intr`, paged | CODE_WRITTEN_UNTESTED |
| uniprot | UniProt REST | Accessions for antigen genes | `rest.uniprot.org/uniprotkb/search` | CODE_WRITTEN_UNTESTED |
| binding predictor | IEDB MHC-II tools API | Peptide x DRB1 percentile rank | `tools-cluster-interface.iedb.org/tools_api/mhcii/`, POST params method, sequence_text, allele, length. Parameters and output columns unverified. Alternative: `predictor: precomputed` with `data/raw/binding/predictions.csv` (peptide, allele, percentile_rank) from NetMHCIIpan or similar | CODE_WRITTEN_UNTESTED |
| immport | ImmPort | RA immune study data | not implemented | OUT_OF_SCOPE (post-MVP) |
| ukb | UK Biobank | Genotype + RA status | needs application | OUT_OF_SCOPE |
| pdb, alphafold_db | RCSB PDB, AlphaFold DB | Reference structures | not implemented | OUT_OF_SCOPE (post-MVP) |

## GEO candidates

Earlier notes suggested GSE93272 and GSE15573 (blood). UNVERIFIED. Before adding to `config.yaml`, confirm tissue, platform, sample counts, and whether the matrix uses gene symbols or probe IDs. Probe IDs need a `{accession}_probe_map.tsv` (columns ID, gene) in `data/raw/geo/`.

## Known data caveats

- IEDB RA data skews toward European-ancestry HLA alleles.
- Citrullination and other modifications are not represented in sequence-only binding predictions. `modified` flags rows where IEDB lists a modification.
- Antigen name to gene mapping uses a curated alias table in `ingest/uniprot.py`. Review it against real IEDB antigen names.
- Raw file hashes and access dates are logged in `backend/data/raw/manifest.json`.

## Status update 2026-12-02

Run on real data: imgt_hla, iedb (tcell export, browser headers needed, bcell download returns empty and is skipped), gwas (file found by reading the EBI directory listing), trials and uniprot (ran without errors, output not yet inspected). IEDB MHC-II API verified with one request. Still open: allele_freq CSV, GEO accessions, bcell export.
