# Open-source evaluation — SkillBridge KSA

Evaluated 2026-07-18 (web-verified where noted; "unverified" flags remain open). Constraint set: offline MVP (no live scraping, no runtime model downloads), lightweight dependencies, deterministic baseline first, S–M scope. Reuse happens only through replaceable adapters; we do not clone or rename any existing product.

| Component | License | Maintenance | Decision |
|---|---|---|---|
| ESCO taxonomy | EUPL 1.2 / EU open-data reuse (free for any purpose, attribution) | Active (European Commission) | **Use** — canonical skill taxonomy |
| CAMeL Tools | MIT | Active (v1.6.0, Jun 2026) | **Adapt ideas** now; optional swap-in later |
| ESCO Skill Extractor | MIT | Low activity (single maintainer, Jun 2025) | **Adapt ideas** (embedding approach, post-MVP) |
| Tabiya Livelihoods Classifier | MIT (code), CC BY 4.0 (data) | Active but pre-1.0 beta | **Adapt ideas** (ESCO entity-linking design, post-MVP) |
| UniSkill | Unverified | Single-paper artifact | **Skip** (mismatch — see below) |
| ArabJobs dataset | **Research-only** (no OSI license) | Static artifact (Oct 2025) | **Adapt ideas** — schema/method reference only; not bundled |
| JobSpy | MIT | Very active | **Skip for MVP** (live scraping — out of scope) |
| AI Job Scraper (BjornMelin) | MIT | Active, no releases | **Adapt ideas** (Streamlit+SQL app structure reference) |

## Details and rationale

### ESCO taxonomy — USE
European Commission classification (~14k skills), downloadable CSVs, reusable free of charge for any purpose per Commission Decision 2011/833/EU; the ESCO API is EUPL 1.2. Actively maintained; Arabic is among the download languages (completeness of Arabic labels unverified). **Integration**: we vendor a curated ~60-skill ICT subset as `data/sample/esco_skills_subset.csv` behind `skillbridge/taxonomy.py`; swapping in the full official CSV later only changes that file. Attribution: "© European Union, ESCO classification" in README. Risk: very low.

### CAMeL Tools — ADAPT IDEAS (MVP), optional dependency later
MIT, actively maintained (v1.6.0, Jun 2026), the reference toolkit for Arabic NLP. However, install requires a Rust compiler + CMake/Boost and separate `camel_data` model downloads — heavy for an offline S–M Streamlit MVP. **Decision**: reimplement the small set of normalization rules we need (diacritic/tatweel removal, alef/ya unification) in `skillbridge/cleaning.py` (~30 lines, our code, CAMeL-style conventions). The cleaning functions are a seam: CAMeL can replace them later for morphology/dialect ID without touching callers. Risk if adopted later: build-toolchain friction in Docker; pre-fetch `camel_data` at image build time.

### ESCO Skill Extractor — ADAPT IDEAS
MIT pip package matching text to ESCO skills via sentence-transformer embeddings (MiniLM) + cosine similarity. Low-activity single-maintainer project; heavy deps (PyTorch, transformers, flask); needs a model download at first run; English-oriented embeddings — weak for Arabic. **Decision**: MVP ships a deterministic keyword/alias extractor behind the `SkillExtractor` protocol (`skillbridge/extraction.py`). The embedding-vs-ESCO similarity idea is the designated post-MVP experiment, adopted only if it beats the baseline on our labeled AR/EN eval set (per requirement 4).

### Tabiya Livelihoods Classifier — ADAPT IDEAS
MIT code, CC BY 4.0 data; recent commits (Jul 2026) but pre-1.0. Two-stage design (entity extraction → ESCO linking via vector similarity) is a good reference architecture. Needs gated HF model download; no confirmed Arabic support. **Decision**: not a drop-in for Saudi Arabic ads; its architecture informs the post-MVP extractor experiment. Same adapter seam as above.

### UniSkill — SKIP
The only verifiable match is "UniSkill: A Dataset for Matching University Curricula to Professional Competencies" (arXiv 2603.03134) — English-only, curriculum-to-ESCO alignment, single-paper artifact, license unverified. Not job-ad skill extraction. Its *concept* (mapping course descriptions to ESCO skills) is exactly what our `CourseSkill` mapping does with the same keyword extractor — that idea is acknowledged here. If a different "UniSkill" was intended, re-specify; closer multilingual work exists (e.g. ESCOXLM-R) for the post-MVP experiment.

### ArabJobs dataset — REFERENCE ONLY (licensing)
8.5k Arabic job ads (EG/JO/SA/AE), ArabicNLP 2025. **README states "License: Research-only"** — not OSI-approved; bundling it in a product MVP is a licensing risk without the author's permission. **Decision**: do not ship it. We use its field schema as a reference for our jobs schema and keep it in mind as an external evaluation corpus for research use. Our sample data is generated, seeded, and committed — fully redistributable.

### JobSpy — SKIP (scope)
MIT, very active, but it is a live scraper (LinkedIn/Indeed/…): anti-bot blocking, proxies, ToS risk, inherently online. The MVP must work without live scraping; ingestion accepts any CSV/JSON matching our documented schema, so JobSpy output could be converted offline later without code changes to the pipeline.

### AI Job Scraper (BjornMelin/ai-job-scraper) — REFERENCE ONLY
MIT, active; local-first Streamlit + SQLModel job app, but built around live scraping (JobSpy) plus a local-LLM filtering stack. Conflicts with offline/deterministic constraints. Its app structure (Streamlit UI decoupled from a SQL-backed data layer) matches the architecture we chose independently.

## Boundary between open source and our work

**Reused**: ESCO skill labels/groups (curated subset, attributed); normalization conventions inspired by CAMeL Tools (reimplemented); architectural ideas from ESCO Skill Extractor / Tabiya (not their code).

**Ours**: Saudi bilingual alias table (`data/sample/aliases_sa.csv`), Arabic labels for the taxonomy subset, all cleaning rules (cities, titles, experience levels, dedupe), curriculum→skill mapping, every scoring formula, explainable recommendation logic, the labeled AR/EN evaluation set, all tests, the dashboard, and all code in `skillbridge/`.
