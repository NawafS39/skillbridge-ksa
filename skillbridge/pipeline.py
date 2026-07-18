"""End-to-end pipeline: load -> clean -> dedupe -> detect language ->
extract skills -> classify -> persist."""
from __future__ import annotations

import logging
from dataclasses import dataclass, field
from datetime import date, datetime
from pathlib import Path

from .classification import classify_job
from .cleaning import dedupe_jobs, detect_language, normalize_city, normalize_text, normalize_title, parse_experience
from .config import SAMPLE_DIR
from .db import get_engine, init_db, session_scope
from .extraction import KeywordSkillExtractor
from .ingestion import load_curriculum, load_jobs
from .models import Course, CourseSkill, Job, JobSkill, SkillRow
from .taxonomy import build_alias_index, load_aliases, load_taxonomy

logger = logging.getLogger(__name__)


@dataclass
class PipelineReport:
    n_raw: int
    n_deduped: int
    n_jobs: int
    n_skills_extracted: int
    n_courses: int
    errors: list[str] = field(default_factory=list)


def _parse_posted_date(raw: str) -> date | None:
    if not raw:
        return None
    raw = str(raw).strip()
    if not raw or raw.lower() == "nan":
        return None
    for fmt in ("%Y-%m-%d", "%Y/%m/%d"):
        try:
            return datetime.strptime(raw, fmt).date()
        except ValueError:
            continue
    return None


def run_pipeline(
    jobs_path: str | Path,
    curriculum_path: str | Path,
    db_path: str | Path | None = None,
) -> PipelineReport:
    errors: list[str] = []

    jobs_df = load_jobs(jobs_path)
    n_raw = len(jobs_df)

    curriculum = load_curriculum(curriculum_path)

    taxonomy = load_taxonomy()
    aliases = load_aliases(taxonomy=taxonomy)
    alias_index = build_alias_index(taxonomy, aliases)
    extractor = KeywordSkillExtractor(alias_index)

    # --- clean columns ---
    jobs_df["title_norm"] = jobs_df["title"].apply(normalize_title)
    jobs_df["city_norm"] = jobs_df["city"].apply(normalize_city)
    jobs_df["description_norm"] = jobs_df["description"].apply(lambda d: normalize_text(d))
    jobs_df["experience_level"] = jobs_df["experience"].apply(parse_experience)

    # --- dedupe ---
    jobs_df, n_removed = dedupe_jobs(jobs_df)
    n_deduped = len(jobs_df)
    if n_removed:
        logger.info("Removed %d duplicate job rows", n_removed)

    # --- detect language (recomputed, not trusted from source) ---
    jobs_df["language"] = jobs_df.apply(
        lambda r: detect_language(f"{r['title']} {r['description']}"), axis=1
    )

    # --- extract skills + classify + persist ---
    engine = get_engine(db_path)
    init_db(engine)

    n_skills_extracted = 0
    n_courses = 0

    with session_scope(engine) as session:
        for skill_id, skill in taxonomy.items():
            session.add(
                SkillRow(
                    skill_id=skill_id,
                    esco_label=skill.esco_label,
                    esco_group=skill.esco_group,
                    label_ar=skill.label_ar,
                )
            )
        session.flush()

        for _, row in jobs_df.iterrows():
            matches = extractor.extract(f"{row['title']} {row['description']}", row["language"])
            skill_ids = [m.skill_id for m in matches]
            category, reason = classify_job(row["title_norm"], skill_ids, taxonomy)
            job = Job(
                source_id=row.get("job_id"),
                title_raw=row["title"],
                title_norm=row["title_norm"],
                company=row["company"],
                city_raw=row["city"],
                city_norm=row["city_norm"],
                description_raw=row["description"],
                description_norm=row["description_norm"],
                experience_level=row["experience_level"],
                language=row["language"],
                category=category,
                category_reason=reason,
                posted_date=_parse_posted_date(row.get("posted_date")),
                source=row.get("source", ""),
            )
            session.add(job)
            session.flush()
            for m in matches:
                session.add(
                    JobSkill(job_id=job.id, skill_id=m.skill_id, evidence=m.surface, method="keyword")
                )
                n_skills_extracted += 1

        for course in curriculum["courses"]:
            c = Course(
                code=course["code"],
                name_en=course["name_en"],
                name_ar=course["name_ar"],
                description_en=course["description_en"],
                description_ar=course["description_ar"],
                level=course["level"],
            )
            session.add(c)
            session.flush()
            text = " ".join(
                [course["name_en"], course["description_en"], course["name_ar"], course["description_ar"]]
            )
            for m in extractor.extract(text, "mixed"):
                session.add(CourseSkill(course_code=c.code, skill_id=m.skill_id, evidence=m.surface))
            n_courses += 1

    return PipelineReport(
        n_raw=n_raw,
        n_deduped=n_deduped,
        n_jobs=n_deduped,
        n_skills_extracted=n_skills_extracted,
        n_courses=n_courses,
        errors=errors,
    )
