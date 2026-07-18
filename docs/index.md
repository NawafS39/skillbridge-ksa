---
title: "SkillBridge KSA — Case Study"
description: "Bilingual Arabic–English analytics measuring the gap between university IT curricula and Saudi tech job-market demand."
---

# SkillBridge KSA — Case Study

**Bilingual (Arabic–English) analytics that measures the gap between what Saudi universities teach and what the Saudi tech job market demands.**

[**Live Demo**](https://213.199.34.46.sslip.io/skillbridge/) · [**GitHub**](https://github.com/NawafS39/skillbridge-ksa)

![SkillBridge KSA dashboard](assets/screenshot.png)

## Problem

Saudi IT graduates enter a fast-moving job market with little visibility into which of their skills employers actually want. Job ads mix Arabic, English, and transliterated technical terms ("بايثون", "Python", "باور بي آي"), so off-the-shelf English-only skill-extraction tools miss much of the signal. Universities, in turn, have no quantitative view of how well a curriculum covers market demand.

## Solution

A transparent, fully offline analytics pipeline plus a bilingual Streamlit dashboard:

**Pipeline:** ingest job ads (CSV/JSON) and a curriculum → normalize Arabic/English text, Saudi cities, titles, experience levels; deduplicate → extract skills against the ESCO taxonomy using a deterministic bilingual alias matcher → classify jobs into 7 IT categories → compute explainable scores → serve recommendations with evidence.

Every number the dashboard shows is traceable to a documented formula and the underlying job counts — no black boxes.

## Original contribution

- **58 Saudi bilingual skill aliases** mapping Arabic/transliterated surface forms to ESCO skills
- **Arabic-aware cleaning rules** (diacritics, alef/ya variants, Saudi city canonicalization, AR/EN experience parsing)
- **Curriculum→skill mapping** and five transparent scoring formulas (demand, coverage, gap, compatibility, missing-skill value)
- **Explainable recommendations** — every suggestion cites job counts and covering courses
- **Hand-labeled Arabic/English evaluation set** (60 snippets) with per-language metrics

Reused open source is limited to the ESCO taxonomy (curated 60-skill subset, © European Union, free reuse with attribution) and normalization conventions inspired by CAMeL Tools — full audit in [`docs/open-source-evaluation.md`](https://github.com/NawafS39/skillbridge-ksa/blob/main/docs/open-source-evaluation.md).

## Technologies

Python 3.11 · pandas · SQLAlchemy 2 / SQLite · scikit-learn · Streamlit · Plotly · pytest · Docker Compose · Nginx (TLS via Let's Encrypt) · GitHub Actions

## Results (measured on the labeled evaluation set)

| Metric | Overall | Arabic | English |
|---|---|---|---|
| Skill-extraction F1 | **98.8%** | 99.0% | 98.2% |
| Job-classification accuracy | **93.3%** | 96.0% | 88.0% |

302 deduplicated job ads processed, 962 skill mentions extracted, 12-course curriculum mapped; sample curriculum covers **56.3%** of demand-weighted market skills. 67 automated tests including an end-to-end test.

## Limitations

Sample job data is synthetic (generated, seeded, committed for reproducibility); the evaluation set shares the extractor's vocabulary, so real-world recall would be lower; the taxonomy is a curated 60-skill ESCO subset; extraction is exact-match (no paraphrase/stemming). Details in the [README](https://github.com/NawafS39/skillbridge-ksa#limitations).

---

*Built by [Nawaf S.](https://github.com/NawafS39) — MIT licensed.*
