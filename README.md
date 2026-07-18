# SkillBridge KSA — جسر المهارات

[![CI](https://github.com/NawafS39/skillbridge-ksa/actions/workflows/ci.yml/badge.svg)](https://github.com/NawafS39/skillbridge-ksa/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)
[![Python 3.11+](https://img.shields.io/badge/python-3.11+-blue.svg)](pyproject.toml)

Bridging Saudi job-market skill demand with curriculum coverage: extract skills
from bilingual (AR/EN) job ads, score demand/coverage/gaps against a
curriculum, and give students explainable, evidence-backed course-to-career
recommendations.

يربط SkillBridge KSA الطلب على المهارات في سوق العمل السعودي بتغطية المنهج
الدراسي، ويقدّم للطلاب توصيات مهنية قابلة للتفسير ومدعومة بالأدلة.

**[Live Demo](https://213.199.34.46.sslip.io/skillbridge/)** ·
**[Case Study](https://nawafs39.github.io/skillbridge-ksa/)** ·
**[Evaluation report](docs/evaluation-report.md)** ·
**[Open-source audit](docs/open-source-evaluation.md)**

![SkillBridge KSA dashboard](docs/assets/screenshot.png)

## Problem & solution

Saudi IT job ads mix Arabic, English, and transliterated technical terms
("بايثون", "Python", "باور بي آي"); English-only skill-extraction tools miss
much of that signal, and universities have no quantitative view of how well
their curricula track market demand. SkillBridge KSA answers both with a
deterministic, fully offline pipeline: bilingual skill extraction against the
ESCO taxonomy, transparent demand/coverage/gap scoring, and per-student
recommendations where every number carries its evidence.

## Features

- **Bilingual skill extraction** — 58 hand-built Saudi Arabic–English aliases
  over a curated ESCO taxonomy subset; deterministic, explainable matches.
- **Arabic-aware cleaning** — diacritics/orthography normalization, Saudi city
  canonicalization, AR/EN experience-level parsing, dedupe.
- **Job classification** into 7 IT categories with human-readable reasons.
- **Five transparent scores** — skill demand, curriculum coverage, skill gaps,
  student–category compatibility, missing-skill value (formulas below).
- **Explainable recommendations** — top-3 closest job categories and top-5
  highest-value missing skills, each with counts and evidence sentences.
- **Bilingual dashboard** — 6 Streamlit tabs incl. per-category/city demand,
  course→skill map, student advisor, and live evaluation metrics.
- **Measured quality** — hand-labeled AR/EN eval set; 67 tests incl. e2e; CI.

## Technologies

Python 3.11 · pandas · SQLAlchemy 2 / SQLite · scikit-learn · Streamlit ·
Plotly · pytest · Docker & Docker Compose · Nginx + Let's Encrypt ·
GitHub Actions

## Architecture

Deterministic, offline pipeline — no live scraping, no runtime model
downloads. `skillbridge/` is the analytics core; `dashboard/` is a thin
Streamlit view over it.

| Module | Responsibility |
|---|---|
| `skillbridge/ingestion.py` | Load/validate raw jobs (CSV/JSON) and curriculum (JSON) |
| `skillbridge/cleaning.py` | Title/city/experience normalization, Arabic text normalization, dedupe, language detection |
| `skillbridge/taxonomy.py` | ESCO-subset skill taxonomy + Saudi bilingual alias table loading |
| `skillbridge/extraction.py` | `SkillExtractor` protocol + deterministic `KeywordSkillExtractor` |
| `skillbridge/classification.py` | Rule-based job → category classification |
| `skillbridge/pipeline.py` | End-to-end orchestration: load → clean → dedupe → extract → classify → persist |
| `skillbridge/models.py` / `db.py` | SQLAlchemy ORM models + SQLite engine/session helpers |
| `skillbridge/scoring.py` | Every scoring formula (demand, coverage, gap, compatibility, missing-skill value) — see below |
| `skillbridge/recommend.py` | Explainable per-student recommendations built on `scoring.py` |
| `skillbridge/evaluation.py` | Precision/recall/F1 and classification accuracy against the labeled eval set |
| `dashboard/app.py` | Streamlit UI — calls the modules above and shapes figures/tables only |

**Rule: no analytics logic in `dashboard/app.py`.** The dashboard imports only
`skillbridge.*`, `streamlit`, `plotly`, and `pandas`; every number it shows
comes straight out of a `skillbridge` function call, with its evidence.

## Quickstart

```bash
python -m venv .venv
source .venv/bin/activate          # .venv\Scripts\activate on Windows
pip install -e ".[dev]"

python scripts/generate_sample_data.py   # writes data/sample/ (idempotent, seeded)
python scripts/run_pipeline.py           # builds data/skillbridge.db
python scripts/run_evaluation.py         # writes docs/evaluation-report.md

streamlit run dashboard/app.py
```

Run the tests:

```bash
pytest -q
```

## Docker

```bash
docker build -t skillbridge .
docker run -p 8501:8501 skillbridge
```

The image bakes the sample database at build time (`generate_sample_data.py`
+ `run_pipeline.py` run as `RUN` steps), so the container needs no network
access at runtime — open http://localhost:8501.

### Production deployment

The [live demo](https://213.199.34.46.sslip.io/skillbridge/) runs from
`docker-compose.yml` on Ubuntu: the app container has **no public port** and
is reached only through an existing Nginx edge proxy over an internal Docker
network, with HTTPS via Let's Encrypt, `restart: unless-stopped`, a
`/_stcore/health` healthcheck, and rotated JSON logs.

## Scoring formulas

Every formula below is our own design (not borrowed from a paper or library),
documented in full in `skillbridge/scoring.py` docstrings, and every function
that returns a score also returns the evidence needed to reconstruct it by
hand.

**Skill demand** — `skill_demand()`
```
demand(s) = n_jobs_with_skill(s) / n_jobs_total
```
Share of the (optionally category/city-filtered) job set mentioning skill `s`.

**Curriculum coverage index** — `curriculum_coverage()`
```
coverage_index = Σ demand(s)·covered(s) / Σ demand(s)
```
summed over skills with `demand(s) > 0`. `covered(s) ∈ {0, 1}` is 1 if any
course teaches `s`. Skills nobody is hiring for don't count toward or against
coverage. One overall number for "how well does the curriculum track market
demand."

**Skill gap** — `skill_gaps()`
```
gap(s) = demand(s) · (1 − covered(s))
```
High-demand skills the curriculum does *not* teach rank highest — this is the
curriculum's priority list.

**Category compatibility** — `category_compatibility()`
```
compatibility = Σ_{s∈top10} d_c(s)·1[s∈student] / Σ_{s∈top10} d_c(s)
```
where `d_c(s)` is skill `s`'s demand *within* category `c` and `top10` is that
category's 10 highest-demand skills. How well a student's skill set matches
a given job category's most in-demand skills.

**Missing-skill value** — `missing_skill_value()`
```
value(s) = overall_demand(s) · (1 + n_top10_categories(s) / 7)
```
where `n_top10_categories(s)` is the number of (non-"Other") categories whose
top-10 include `s`. Ranks skills the student doesn't have by how broadly
valuable they'd be to learn next — a skill in demand across multiple career
paths outranks an equally-demanded but narrow one.

## Data sources & licenses

- **Generated sample data** (`data/sample/jobs.csv`, `curriculum.json`) —
  synthetic, seeded, deterministic (`scripts/generate_sample_data.py`); MIT,
  same as this repo.
- **ESCO skill taxonomy subset** (`data/sample/esco_skills_subset.csv`) — ©
  European Union, ESCO classification, reusable free of charge for any
  purpose with attribution (Commission Decision 2011/833/EU). Arabic labels
  are our own addition, not part of the original ESCO data.
- **Saudi bilingual alias table** (`data/sample/aliases_sa.csv`) — entirely
  our own contribution.

Full reuse/licensing rationale for every third-party project considered
(CAMeL Tools, ESCO Skill Extractor, Tabiya Livelihoods Classifier, JobSpy,
etc.) is in [`docs/open-source-evaluation.md`](docs/open-source-evaluation.md).

## Original contribution vs. reused

**Reused**: ESCO skill labels/groups (curated subset, attributed);
normalization conventions inspired by CAMeL Tools (reimplemented from scratch,
not the library); architectural ideas from the ESCO Skill Extractor and
Tabiya Livelihoods Classifier projects (not their code — no embeddings, no
model downloads).

**Ours**: the Saudi bilingual alias table, Arabic labels for the taxonomy
subset, all cleaning rules (cities, titles, experience levels, dedupe), the
curriculum→skill mapping, every scoring formula, the explainable
recommendation logic, the labeled AR/EN evaluation set, all tests, the
dashboard, and every line of code in `skillbridge/`. No product is cloned or
renamed; reuse only happens through replaceable adapters (`SkillExtractor`,
`skillbridge/cleaning.py`). See the "Boundary" section of
[`docs/open-source-evaluation.md`](docs/open-source-evaluation.md) for the
full breakdown.

## Evaluation

```bash
python scripts/run_evaluation.py
```

runs extraction (precision/recall/F1) and classification (accuracy,
per-category P/R/F1, confusion matrix) against the hand-labeled 60-row
`data/sample/labeled_eval.csv` set (25 Arabic, 25 English, 10 mixed), prints a
summary, and writes `docs/evaluation-report.md`. The dashboard's Evaluation
tab renders that report plus live-computed metrics on the same labeled set.

Current headline numbers (see `docs/evaluation-report.md` for the full
breakdown, per-language splits, and top error patterns):

| Metric | Overall | Arabic | English | Mixed |
|---|---|---|---|---|
| Extraction F1 | 98.8% | 99.0% | 98.2% | 100% |
| Classification accuracy | 93.3% | 96.0% | 88.0% | 100% |

All numbers are reproduced by CI on every push (`pytest` + the evaluation
script run against the committed labeled set).

## Limitations

- **Synthetic sample data.** `jobs.csv` and `curriculum.json` are generated,
  not scraped from real postings or a real program — they exercise the
  pipeline realistically but are not a market survey.
- **Keyword extractor misses paraphrases.** `KeywordSkillExtractor` is exact
  alias/label matching; it won't catch skill mentions phrased in ways not in
  the alias table (e.g. "Data Scientist" vs. the indexed "Data Science").
- **Evaluation is partly circular.** The labeled AR/EN evaluation snippets were
  authored against the same skill vocabulary the extractor matches on, so the
  headline F1 overstates real-world recall; scores on independently sourced job
  ads (e.g. a research-use corpus like ArabJobs) would be lower.
- **Curated 60-skill ESCO subset**, not the full ~14k-skill ESCO taxonomy.
- **Arabic labels are ours**, not official ESCO translations.
- **No live scraping, by design** — ingestion accepts any CSV/JSON matching
  the documented schema; connecting a real source is a data-loading change,
  not a pipeline rewrite.

## Project layout

```
.
├── .github/workflows/ci.yml
├── Dockerfile
├── docker-compose.yml     # production deployment (internal network, healthcheck)
├── LICENSE
├── README.md
├── conftest.py
├── dashboard/
│   ├── __init__.py
│   └── app.py
├── data/
│   ├── sample/            # committed: jobs.csv, curriculum.json, esco_skills_subset.csv,
│   │                       #   aliases_sa.csv, labeled_eval.csv, README.md
│   └── skillbridge.db     # generated by scripts/run_pipeline.py (not committed)
├── docs/
│   ├── index.md           # public case study (GitHub Pages)
│   ├── cv-entry.md
│   ├── assets/screenshot.png
│   ├── evaluation-report.md
│   └── open-source-evaluation.md
├── plans/                 # phase plans (00–03)
├── scripts/
│   ├── generate_sample_data.py
│   ├── run_pipeline.py
│   └── run_evaluation.py
├── skillbridge/            # analytics core (see Architecture)
└── tests/
```
