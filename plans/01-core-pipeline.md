# Plan 01 — Core pipeline vertical slice

Self-contained spec. Execute exactly; no scope additions. Work dir: repo root `/Users/nawafs/projects/Roaa`.

## Boundaries

- Pure Python analytics package `skillbridge/` — **must not import streamlit or plotly**.
- Deterministic only: no network, no ML models, no randomness except the seeded sample-data generator.
- Type hints on all public functions. Raise `ValueError` with clear messages on malformed input rows (collect row-level errors, don't crash the whole load: skip bad rows, count them, log via `logging`).

## 1. Project config

Create `pyproject.toml`: package name `skillbridge`, version 0.1.0, Python `>=3.11`, deps: `pandas`, `sqlalchemy>=2.0`, `scikit-learn`, `streamlit`, `plotly`, `pydantic>=2`. Dev deps (`[project.optional-dependencies] dev`): `pytest`, `pytest-cov`. Add `[tool.pytest.ini_options] testpaths=["tests"]`. Also create `.gitignore` (venv, `__pycache__`, `*.db`, `.pytest_cache`, `.streamlit/`).

Create `skillbridge/config.py`:

```python
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT / "data"
SAMPLE_DIR = DATA_DIR / "sample"
DB_PATH = DATA_DIR / "skillbridge.db"
CATEGORIES = ["Data and Analytics", "Software Development", "Cybersecurity",
              "Cloud and DevOps", "Networking", "IT Support", "Other"]
```

## 2. Sample data (committed AND regenerable)

`scripts/generate_sample_data.py` — seeded (`random.Random(42)`), writes the files below into `data/sample/`. Run it once and **commit the outputs**. It must be idempotent (same seed → same files).

### 2a. `data/sample/jobs.csv` — 320 rows

Columns: `job_id,title,company,city,description,experience,posted_date,source,language`.

Generator builds jobs from templates so text is realistic, bilingual, and skill-bearing:

- Category mix over the 7 canonical categories (config.CATEGORIES), roughly: Data 60, SoftDev 70, Cyber 45, Cloud 45, Networking 30, IT Support 40, Other 30.
- Language mix: ~40% `ar`, ~40% `en`, ~20% `mixed` (Arabic sentence with embedded English tech terms — common in Saudi ads).
- Per category define 6–10 title templates in both languages (e.g. `"محلل بيانات"`/`"Data Analyst"`, `"مهندس أمن سيبراني"`/`"Cybersecurity Engineer"`, `"مطور برمجيات"`, `"مهندس DevOps"`, `"أخصائي دعم فني"`, `"مدير مشاريع"` for Other) and description templates that each embed 3–6 skill mentions drawn from the alias table / ESCO labels below (mix of Arabic aliases and English terms).
- Cities drawn (weighted) from raw variants that the cleaner must normalize: `الرياض, Riyadh, riyadh, جدة, Jeddah, Jedda, الدمام, Dammam, مكة, Makkah, المدينة المنورة, Madinah, الخبر, Khobar, تبوك, Tabuk, أبها, Abha, بريدة, Buraydah, عن بعد, Remote`.
- Experience raw variants: `خريج جديد, حديث التخرج, fresh graduate, entry level, 0-2 years, 1-3 سنوات, 3-5 years, خبرة 5 سنوات, senior, +7 years, قائد فريق, lead, غير محدد, ""`.
- Company: ~25 fictional Saudi-flavored names (e.g. "شركة التقنية الوطنية", "NeoTech Arabia").
- `posted_date`: dates in 2026-01..2026-06. `source`: one of `sample_a`, `sample_b`.
- **Inject duplicates deliberately**: ~15 exact duplicates (same title/company/description, different job_id) and ~10 near-duplicates (same content, different casing/diacritics/whitespace). 320 rows total including duplicates.
- Some titles carry noise the cleaner strips: `"مطلوب "` prefix, `" - عاجل"`, `"(Urgent)"`, trailing `" | Riyadh"`.

### 2b. `data/sample/curriculum.json`

One IT bachelor program, 12 courses. Shape:

```json
{"program": {"name_en": "B.Sc. Information Technology", "name_ar": "بكالوريوس تقنية المعلومات", "institution": "Sample Saudi University"},
 "courses": [{"code": "IT101", "name_en": "...", "name_ar": "...", "description_en": "...", "description_ar": "...", "level": 1}]}
```

Courses (with descriptions naming concrete skills in BOTH languages so keyword extraction maps them): IT101 Intro to Programming (Python, algorithms); IT102 Databases (SQL, database design); IT201 Web Development (HTML, JavaScript, APIs); IT202 Computer Networks (networking, Cisco, TCP/IP); IT203 Operating Systems (Linux, Windows Server); IT301 Data Analysis (Excel, statistics, data visualization, Power BI); IT302 Information Security Fundamentals (information security, network security); IT303 Software Engineering (Git, testing, project management); IT304 Cloud Fundamentals (cloud computing, AWS); IT401 Machine Learning Intro (machine learning, Python, statistics); IT402 Mobile Development (mobile development); IT403 Capstone Project (project management, APIs, Git).

### 2c. `data/sample/esco_skills_subset.csv` — canonical taxonomy

Columns: `skill_id,esco_label,esco_group,label_ar`. ~60 rows. `skill_id` is a slug (`python`, `sql`, `machine-learning`, …). `esco_label` is the ESCO preferred label (e.g. `Python (computer programming)` → keep simple label `Python` but stay close to ESCO naming). `esco_group` one of: `programming languages`, `data science and analytics`, `databases`, `security`, `cloud and infrastructure`, `networking`, `support and operations`, `software engineering practices`, `business and management`. `label_ar` = Arabic preferred label.

Must include at least: python, java, javascript, typescript, sql, nosql, html-css, react, nodejs, git, apis, test-automation, agile, project-management, business-analysis, data-analysis, data-science, data-engineering, data-visualization, statistics, machine-learning, deep-learning, artificial-intelligence, excel, power-bi, tableau, data-warehouse, etl, cybersecurity, information-security, network-security, penetration-testing, incident-response, splunk, endpoint-security, siem, cloud-computing, aws, azure, gcp, docker, kubernetes, devops, ci-cd, terraform, linux, windows-server, networking, cisco, tcp-ip, firewalls, vpn, technical-support, help-desk, itil, active-directory, sap, mobile-development, web-development, oracle-db.

Header comment row is not allowed in CSV; instead add `data/sample/README.md` noting: subset curated from the ESCO classification (© European Union, ESCO v1.2, used under ESCO free-use terms with attribution); Arabic labels are our contribution.

### 2d. `data/sample/aliases_sa.csv` — Saudi bilingual aliases (OUR contribution)

Columns: `alias,lang,skill_id,note`. **Use exactly this table** (48 rows), then the generator may reference it:

| alias | lang | skill_id |
|---|---|---|
| بايثون | ar | python |
| لغة بايثون | ar | python |
| جافا | ar | java |
| جافا سكريبت | ar | javascript |
| اس كيو ال | ar | sql |
| سيكوال | ar | sql |
| قواعد البيانات | ar | sql |
| قواعد بيانات | ar | sql |
| تحليل البيانات | ar | data-analysis |
| محلل بيانات | ar | data-analysis |
| علم البيانات | ar | data-science |
| هندسة البيانات | ar | data-engineering |
| مستودع البيانات | ar | data-warehouse |
| تصور البيانات | ar | data-visualization |
| التصور البياني | ar | data-visualization |
| الإحصاء | ar | statistics |
| تعلم الآلة | ar | machine-learning |
| التعلم الآلي | ar | machine-learning |
| التعلم العميق | ar | deep-learning |
| الذكاء الاصطناعي | ar | artificial-intelligence |
| اكسل | ar | excel |
| إكسل | ar | excel |
| باور بي اي | ar | power-bi |
| تابلو | ar | tableau |
| الأمن السيبراني | ar | cybersecurity |
| امن سيبراني | ar | cybersecurity |
| أمن المعلومات | ar | information-security |
| امن الشبكات | ar | network-security |
| اختبار الاختراق | ar | penetration-testing |
| الاستجابة للحوادث | ar | incident-response |
| سبلانك | ar | splunk |
| الحوسبة السحابية | ar | cloud-computing |
| حوسبة سحابية | ar | cloud-computing |
| أمازون ويب سيرفسز | ar | aws |
| ازور | ar | azure |
| أزور | ar | azure |
| دوكر | ar | docker |
| كوبرنيتيس | ar | kubernetes |
| ديف أوبس | ar | devops |
| لينكس | ar | linux |
| ويندوز سيرفر | ar | windows-server |
| الشبكات | ar | networking |
| سيسكو | ar | cisco |
| جدار الحماية | ar | firewalls |
| دعم فني | ar | technical-support |
| مكتب المساعدة | ar | help-desk |
| اكتيف دايركتوري | ar | active-directory |
| ساب | ar | sap |

Also add English/mixed alias rows for common shorthand: `ml→machine-learning (en)`, `ai→artificial-intelligence (en)`, `k8s→kubernetes (en)`, `js→javascript (en)`, `powerbi→power-bi (en)`, `power bi→power-bi (en)`, `ci/cd→ci-cd (en)`, `pen testing→penetration-testing (en)`, `sec ops→incident-response (en)`, `sql server→sql (en)`. English ESCO labels themselves are matched directly from the taxonomy (extraction handles that; aliases are *additional* surface forms).

### 2e. `data/sample/labeled_eval.csv`

Leave for Plan 02 — do NOT create.

## 3. `skillbridge/cleaning.py` (OUR local rules)

- `normalize_arabic(text: str) -> str`: remove tashkeel (U+064B–U+0652) and tatweel (U+0640); normalize `أ إ آ ٱ → ا`, `ى → ي`, `ؤ → و`? (no — keep ؤ/ئ as-is), `ة → ه` **only for matching copies, not display** — implement as option `for_matching: bool = False`; collapse whitespace. (Rules adapted from common Arabic NLP practice, CAMeL-style, reimplemented — no dependency.)
- `normalize_text(text: str, lang_hint: str | None = None) -> str`: strip, collapse whitespace, lowercase Latin, apply `normalize_arabic`, remove zero-width chars (U+200B–U+200F, U+FEFF).
- `normalize_city(raw: str) -> str`: map every raw variant listed in §2a (both scripts, case-insensitive, after normalization) to canonical English: Riyadh, Jeddah, Dammam, Makkah, Madinah, Khobar, Tabuk, Abha, Buraydah, Remote; unknown → `Other`.
- `normalize_title(raw: str) -> str`: strip noise prefixes/suffixes (`مطلوب`, `عاجل`, `urgent`, trailing `| <city>`, parentheticals containing urgent), then `normalize_text`.
- `parse_experience(raw: str) -> str`: return one of `fresh|junior|mid|senior|lead|unspecified`. AR+EN regex rules: fresh (خريج, حديث التخرج, fresh, entry, 0-2, 0-1); junior (1-3, junior, مبتدئ); mid (3-5, mid, 4 سنوات); senior (5+, senior, خبير, 5 سنوات and above, +7); lead (lead, قائد, مدير فريق). Empty/none → unspecified.
- `detect_language(text: str) -> str`: `ar` if >70% of letters Arabic-script, `en` if >70% Latin, else `mixed`.
- `dedupe_jobs(df: pandas.DataFrame) -> tuple[DataFrame, int]`: drop rows whose fingerprint `sha1(normalize_text(title, for matching) + company.lower() + normalize_text(description)[:200])` repeats; return (deduped_df, n_removed).

## 4. `skillbridge/taxonomy.py`

- `@dataclass(frozen=True) Skill: skill_id, esco_label, esco_group, label_ar`.
- `load_taxonomy(path=...) -> dict[str, Skill]`, `load_aliases(path=...) -> list[Alias]` (Alias: alias, lang, skill_id). Validate every alias `skill_id` exists in taxonomy — raise `ValueError` listing unknown ids.
- `build_alias_index(taxonomy, aliases) -> dict[str, str]`: normalized surface form → skill_id. Include: every alias (normalized with `for_matching=True`), every `esco_label` lowercased, every `label_ar` normalized, plus each skill_id with `-`→` `. Longer-form entries must win over substrings at match time (extraction handles it).

## 5. `skillbridge/extraction.py`

- `class SkillExtractor(Protocol): def extract(self, text: str, lang: str) -> list[SkillMatch]` where `SkillMatch = (skill_id, surface, start, end)` dataclass. This protocol is the adapter seam for future embedding extractors (ESCO Skill Extractor / Tabiya) — say so in the docstring.
- `KeywordSkillExtractor(alias_index)`: deterministic. Build one regex per surface form with boundaries: for Latin surfaces use `(?<![A-Za-z0-9])surface(?![A-Za-z0-9])` case-insensitive; for Arabic surfaces allow optional leading `ال` and match on the `for_matching`-normalized text (keep an offset map or match on normalized text and report normalized offsets — acceptable). Prefer longest match on overlap (sort surfaces by length desc; skip spans already covered). Dedupe repeated skill_ids per document but keep first surface+offset as `evidence`.

## 6. `skillbridge/classification.py`

`classify_job(title_norm: str, skill_ids: list[str], taxonomy) -> tuple[str, str]` returning `(category, reason)`. Rule-based:

- Map esco_group → category: data science and analytics/databases→Data and Analytics (databases also counts toward Software Development at half weight); programming languages/software engineering practices→Software Development; security→Cybersecurity; cloud and infrastructure→Cloud and DevOps; networking→Networking; support and operations→IT Support; business and management→Other.
- Score per category: +1 per extracted skill mapped to it (databases: 1.0 Data, 0.5 SoftDev).
- Title keywords (AR+EN) get +3: e.g. محلل بيانات/data analyst/بيانات→Data; مطور/developer/مهندس برمجيات/software→SoftDev; أمن/security/سيبراني→Cyber; سحاب/cloud/devops→Cloud; شبكات/network→Networking; دعم/support/help desk→IT Support.
- Highest score wins; ties broken by CATEGORIES order; score 0 → Other. `reason` = human-readable, e.g. `"title matched 'محلل بيانات' (+3); skills: sql, power-bi (+2)"`.

## 7. `skillbridge/models.py` + `db.py`

SQLAlchemy 2.0 typed ORM (`Mapped`/`mapped_column`), SQLite at `config.DB_PATH`:

- `Job(id pk, source_id, title_raw, title_norm, company, city_raw, city_norm, description_raw, description_norm, experience_level, language, category, category_reason, posted_date, source)`
- `SkillRow(skill_id pk, esco_label, esco_group, label_ar)`
- `JobSkill(job_id fk, skill_id fk, evidence, method)` (method=`keyword`)
- `Course(code pk, name_en, name_ar, description_en, description_ar, level)`
- `CourseSkill(course_code fk, skill_id fk, evidence)`

`db.py`: `get_engine(path=None)`, `init_db(engine)` (create_all after dropping — pipeline is rebuild-from-scratch), `session_scope()` contextmanager.

## 8. `skillbridge/ingestion.py` + `pipeline.py` + script

- `load_jobs(path) -> DataFrame` — accepts `.csv` or `.json` (list of objects, same fields). Validate required columns; skip+count bad rows (missing title or description).
- `load_curriculum(path) -> dict` with shape validation.
- `pipeline.run_pipeline(jobs_path, curriculum_path, db_path=None) -> PipelineReport` (dataclass: n_raw, n_deduped, n_jobs, n_skills_extracted, n_courses, errors: list[str]). Steps: load → clean columns → dedupe → detect language → extract skills (title+description) → classify → persist all tables. Course skills: run extractor over `name_en+description_en+name_ar+description_ar`.
- `scripts/run_pipeline.py`: argparse (`--jobs`, `--curriculum`, `--db`, defaults to sample paths), prints the report.

## 9. Tests (`tests/`)

`test_cleaning.py` (tashkeel/alef/city/experience/title-noise/dedupe cases incl. Arabic examples), `test_taxonomy.py` (load, unknown-alias ValueError), `test_extraction.py` (Arabic alias match with ال prefix; English boundary: `java` must NOT match inside `javascript`; mixed-language text; longest-match wins), `test_classification.py` (one job per category + Other fallback), `test_ingestion.py` (CSV+JSON load, bad-row skip), `test_pipeline.py` (run on sample data into tmp db: assert ≥300 jobs after dedupe, ≥40 aliases loaded, every job has category, ≥80% of jobs have ≥1 skill).

## 10. Verification (run before finishing; all must pass)

```bash
cd /Users/nawafs/projects/Roaa
python -m venv .venv && .venv/bin/pip install -q -e ".[dev]"
.venv/bin/python scripts/generate_sample_data.py
.venv/bin/python scripts/run_pipeline.py
.venv/bin/pytest -q
```

Report: test summary, pipeline report numbers, any deviations from this spec.
