# CV entry — SkillBridge KSA

Use the short or long form below verbatim on a CV/LinkedIn.

## Short form

> **SkillBridge KSA** — Bilingual Arabic–English analytics platform measuring the gap between university IT curricula and Saudi tech job-market demand. Python, SQLAlchemy/SQLite, Streamlit, Docker; deterministic ESCO-based skill extraction with 58 hand-built Saudi bilingual aliases; 98.8% extraction F1 / 93.3% classification accuracy on a hand-labeled AR/EN evaluation set; 67 automated tests, CI, and a live HTTPS deployment.
> [github.com/NawafS39/skillbridge-ksa](https://github.com/NawafS39/skillbridge-ksa)

## Long form (project section)

**SkillBridge KSA — Curriculum ↔ Job-Market Skill-Gap Analytics** · *Personal project, 2026*
[github.com/NawafS39/skillbridge-ksa](https://github.com/NawafS39/skillbridge-ksa) · [Live demo](https://213.199.34.46.sslip.io/skillbridge/) · [Case study](https://nawafs39.github.io/skillbridge-ksa/)

- Designed and built an end-to-end, fully offline analytics pipeline (ingestion → Arabic/English cleaning → ESCO-based skill extraction → job classification → transparent scoring → explainable recommendations) in typed Python with SQLAlchemy/SQLite.
- Authored a 58-entry Saudi bilingual skill-alias lexicon and Arabic-aware normalization rules (diacritics, orthographic variants, Saudi cities, AR/EN experience levels), enabling skill extraction from mixed-language Gulf job ads.
- Defined five transparent scoring formulas (skill demand, curriculum coverage, gap, student–category compatibility, missing-skill value); every dashboard recommendation cites its evidence.
- Built a hand-labeled 60-snippet AR/EN evaluation set; measured 98.8% extraction F1 and 93.3% classification accuracy with per-language breakdowns and error analysis.
- Shipped a bilingual Streamlit + Plotly dashboard, 67 pytest tests (unit + end-to-end), GitHub Actions CI, and a Dockerized deployment behind Nginx with HTTPS on a Ubuntu VPS.

## Skills keywords

Python · pandas · SQLAlchemy · SQLite · scikit-learn · Streamlit · Plotly · NLP (Arabic/English) · ESCO taxonomy · Docker · Docker Compose · Nginx · Let's Encrypt · GitHub Actions · pytest · Linux
