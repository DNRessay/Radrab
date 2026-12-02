# RA Dry Lab

Open, reproducible computational pipeline that goes from global human rheumatoid arthritis (RA) data to ranked, testable hypotheses for wet labs. It generates candidates and evidence. It makes no clinical claims.

**AI agents: read `docs/AI_CONTEXT.md` first, then `docs/TASKS.md`.**

## Layout

```
backend/    Python pipeline: ingest, analysis, CLI, tests
frontend/   React (Vite + TS) results viewer, deployed on Cloudflare Pages
docs/       Plan, MVP, tasks, data sources, architecture, decisions, AI context
```

## Run

```
make setup
make test
make run        # run-all (needs the source data; use the Pipeline workflow for the full run): ingest, analyse, validate, export to frontend/public/data
make demo       # synthetic data to preview the UI (clearly labelled in the UI)
make dev        # frontend dev server
```

Single steps: `cd backend && python -m ra_lab.cli status | download <src> | clean <src> | analyze <step> | export`

## Database

Neon Postgres stores cleaned tables, results and the IEDB prediction cache, so reruns resume instead of starting over. Set `DATABASE_URL` (Neon connection string). `python -m ra_lab.cli db-pull` restores, `db-push` saves. Raw downloads are not stored.

## GitHub Actions

| Workflow | Trigger | What it does |
|---|---|---|
| ci.yml | push, PR | backend tests, frontend build |
| pipeline.yml | manual (Actions tab, Run workflow) | db-pull, run-all, db-push, commits exported JSON, then deploys |
| deploy.yml | push to frontend/**, called by pipeline | builds the frontend and deploys to Cloudflare Pages |

Secrets: `DATABASE_URL`, `CLOUDFLARE_API_TOKEN`, `CLOUDFLARE_ACCOUNT_ID`. Variable: `CF_PAGES_PROJECT`. Manual inputs live in `backend/inputs/` (for example `allele_freq.csv`).

## Docs

| File | Purpose |
|---|---|
| docs/AI_CONTEXT.md | Rules and read order for any AI continuing the work |
| docs/PLAN.md | Phases 0-8, exit criteria, risks |
| docs/MVP.md | Minimum useful version |
| docs/TASKS.md | Task checklist and progress log (source of truth for status) |
| docs/DATA_SOURCES.md | Every dataset, access method, verification status |
| docs/ARCHITECTURE.md | Structure, data flow, conventions |
| docs/DECISIONS.md | Decision log |
