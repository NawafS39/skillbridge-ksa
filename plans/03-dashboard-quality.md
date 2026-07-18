# Plan 03 — Dashboard, Docker, README, e2e

Prereq: Plans 01–02 done (`skillbridge` package complete: pipeline, scoring, recommend, evaluation; sample data + eval set committed; venv at `.venv`). Work dir: repo root.

## 1. `dashboard/app.py` (Streamlit + Plotly — thin UI layer)

Rules: import ONLY `skillbridge.*`, streamlit, plotly, pandas. No analytics logic in this file beyond calling package functions and shaping figures. Use `@st.cache_data` for frame loading. If the DB is missing, show a friendly error telling the user to run `python scripts/run_pipeline.py` — do not crash. Bilingual touch: page title "SkillBridge KSA — جسر المهارات", skill tables show both `esco_label` and `label_ar`.

Sidebar: global filters — category (multiselect), city (multiselect); applied to demand views.

Tabs (exactly these 6):
1. **Top Skills / أعلى المهارات** — bar chart of top-20 skills by demand (Plotly horizontal bar, % axis), table with n_jobs, demand %, AR label. Respects filters.
2. **By Category & City** — heatmap (skills × category demand) for top-15 skills; second chart: demand by city for a selected skill (selectbox).
3. **Curriculum Coverage / تغطية المنهج** — overall coverage index (st.metric), table of skills with demand, covered ✓/✗, covering courses; gap chart: top-15 gap scores with covered/uncovered coloring.
4. **Course → Skill Map** — table per course (code, name_en, name_ar, mapped skills with evidence surfaces); plus a coverage count per course bar chart.
5. **Student Advisor / المرشد** — multiselect of completed course codes (default: first 6). Shows: student skills; top-3 closest job categories (bar of compatibility % + matched/missing skill chips via st.write); top-5 highest-value missing skills table (value, `why` evidence); the `explanations` list rendered as bullet sentences. Everything comes from `recommend_for_student` — render its evidence verbatim.
6. **Evaluation / التقييم** — if `docs/evaluation-report.md` exists, render it (`st.markdown` of file contents); else instruct to run `scripts/run_evaluation.py`. Also render metric numbers live by calling `skillbridge.evaluation` on the labeled set (small, fast).

Every recommendation/score shown must display its evidence (counts, %, source rows) — no bare numbers without explanation.

## 2. End-to-end test

`tests/test_e2e.py::test_end_to_end`: in a tmp dir DB — run `run_pipeline` on the committed sample data, then: assert ≥300 jobs; assert coverage_index ∈ (0,1); get `recommend_for_student` for 4 course codes → 3 categories + 5 missing skills with non-empty `why` and explanations; run `evaluate_extraction` on the labeled set → F1 > 0.6; run classification eval → accuracy > 0.6. One test function, marked `@pytest.mark.e2e` but running by default.

Smoke-test the dashboard import: `tests/test_dashboard_imports.py` — `importlib.import_module("dashboard.app")` must not execute Streamlit runtime errors: guard app top-level with `st.set_page_config` only (Streamlit tolerates bare-mode import); simply assert import succeeds. Add `dashboard/__init__.py`.

## 3. Docker

`Dockerfile`: `python:3.11-slim`; copy project; `pip install .`; run pipeline at build time to bake the sample DB (`RUN python scripts/generate_sample_data.py && python scripts/run_pipeline.py`); `EXPOSE 8501`; `CMD ["streamlit", "run", "dashboard/app.py", "--server.address=0.0.0.0"]`. Add `.dockerignore` (.venv, .git, *.db outside data, __pycache__, .pytest_cache). No network needed at runtime.

## 4. `README.md`

Sections (concise, ~150 lines): What it is (bilingual one-liner AR+EN); Architecture (module table + the no-Streamlit-in-analytics rule); Quickstart (venv, generate data, run pipeline, run evaluation, `streamlit run dashboard/app.py`); Docker usage; **Scoring formulas** (copy the exact formulas from `skillbridge/scoring.py` docstrings: demand, coverage index, gap, compatibility, missing-skill value — with one-line interpretation each); Data sources & licenses (generated sample data — MIT with the repo; ESCO subset "© European Union, ESCO classification, free reuse with attribution"; link `docs/open-source-evaluation.md`); Original contribution vs reused (summarize the boundary section of the evaluation doc); Evaluation (how to run, where the report lands, current headline numbers); Limitations (synthetic sample data; keyword extractor misses paraphrases; curated 60-skill subset not full ESCO; Arabic labels ours not official; no live scraping by design); Project layout tree. Add `LICENSE` file: MIT, copyright 2026 SkillBridge KSA contributors.

## 5. Verification (all must pass; report results)

```bash
cd /Users/nawafs/projects/Roaa
.venv/bin/pytest -q
.venv/bin/python -c "import dashboard.app" 2>&1 | head -5   # no traceback
timeout 25 .venv/bin/streamlit run dashboard/app.py --server.headless true & sleep 12; curl -sf http://localhost:8501 >/dev/null && echo DASH_OK; kill %1
docker build -t skillbridge . && echo DOCKER_OK   # skip with a note if docker daemon unavailable
```

Report: test summary, DASH_OK/DOCKER_OK status, deviations.
