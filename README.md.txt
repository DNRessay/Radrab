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
make run        # run-all: ingest, analyse, validate, export to frontend/public/data
make demo       # synthetic data to preview the UI (clearly labelled in the UI)
make dev        # frontend dev server
```

Single steps: `cd backend && python -m ra_lab.cli status | download <src> | clean <src> | analyze <step> | export`

## Deploy

GitLab CI (`.gitlab-ci.yml`) tests the backend, builds the frontend, and runs `wrangler pages deploy` on the default branch. Set `CLOUDFLARE_API_TOKEN`, `CLOUDFLARE_ACCOUNT_ID`, `CF_PAGES_PROJECT`. Commit the exported JSON in `frontend/public/data/` so the deploy has data.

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
