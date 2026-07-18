# SkillBridge KSA — Milestone Plan

**Scope limit: S–M.** Build the smallest complete end-to-end version first. No scope expansion until slice 1 is working, tested, documented, reproducible.

## Repository audit (2026-07-18)

Repository was empty (greenfield). No existing code, data, or config. Decisions are unconstrained by legacy.

## Architecture (fixed for MVP)

```
skillbridge/            # pure-Python analytics package (NO Streamlit imports)
  config.py             # paths + constants
  models.py             # SQLAlchemy ORM (SQLite)
  db.py                 # engine/session/init helpers
  ingestion.py          # jobs CSV/JSON loader, curriculum JSON loader
  cleaning.py           # AR/EN normalization, cities, titles, experience, dedupe
  taxonomy.py           # ESCO subset + Saudi bilingual aliases
  extraction.py         # SkillExtractor protocol + KeywordSkillExtractor (deterministic baseline)
  classification.py     # rule-based job category classifier
  scoring.py            # demand / coverage / gap / compatibility / missing-skill value
  recommend.py          # explainable recommendations (evidence attached)
  pipeline.py           # ingest → clean → extract → classify → persist
  evaluation.py         # P/R/F1, accuracy, AR vs EN breakdown
dashboard/app.py        # Streamlit UI (thin; only calls skillbridge.*)
scripts/                # generate_sample_data.py, run_pipeline.py, run_evaluation.py
data/sample/            # committed, reproducible sample data
tests/                  # pytest unit tests + one e2e test
docs/                   # open-source-evaluation.md, evaluation-report.md
```

Stack: Python 3.11+, pandas, SQLAlchemy 2.x, SQLite, scikit-learn (metrics only in MVP), Streamlit, Plotly, pytest, Docker. **Offline: no scraping, no model downloads, no network at runtime.**

## Milestones

| # | Milestone | Plan | Executor | Done criteria |
|---|-----------|------|----------|---------------|
| 0 | Repo audit + OSS evaluation + plans | — | planner + research agent | this file + docs/open-source-evaluation.md |
| 1 | Core pipeline vertical slice | plans/01-core-pipeline.md | sonnet | `python scripts/run_pipeline.py` fills SQLite from sample data; unit tests pass |
| 2 | Scoring, recommendations, evaluation | plans/02-scoring-evaluation.md | sonnet | scoring functions + labeled eval set + metrics report; tests pass |
| 3 | Dashboard, Docker, README, e2e | plans/03-dashboard-quality.md | sonnet | Streamlit app renders all 7 views; e2e test passes; docker build works |
| 4 | Acceptance verification | — | planner | all MVP requirements checked against running system |

## Open-source reuse decisions (summary — details in docs/open-source-evaluation.md)

- **ESCO taxonomy**: reuse as canonical skill vocabulary via a curated, committed CSV subset (~60 ICT skills). Attribution in README.
- **CAMeL Tools**: adapt ideas only (normalization rules reimplemented, ~30 lines) — full toolkit too heavy for MVP. `cleaning.py` keeps a swappable function boundary.
- **ESCO Skill Extractor / Tabiya / UniSkill**: embeddings-based; deferred behind the `SkillExtractor` protocol in `extraction.py`. MVP ships deterministic keyword baseline only; embeddings tested post-MVP only if metrics improve.
- **JobSpy / AI Job Scraper / ArabJobs**: not needed at runtime (MVP works without live scraping). Sample data is generated + committed; loaders accept any CSV/JSON matching the documented schema.

## Original contribution (ours, clearly separated)

Saudi bilingual alias table (45+), local cleaning rules (AR normalization, Saudi cities, AR/EN experience levels), curriculum→skill mapping, transparent scoring formulas, explainable recommendations, labeled AR/EN evaluation set, dashboard. All open-source-derived pieces are marked in docs/open-source-evaluation.md and README.
