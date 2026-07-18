"""OUR transparent scoring formulas for demand, curriculum coverage, gaps,
and student/category compatibility.

Every formula here is our own design (not borrowed from a paper/library) and
is documented in its docstring exactly as specified in the plan, so the same
text can be reused verbatim in the README. Every function that produces a
"score" also returns the evidence (counts, matched/missing lists, etc.)
needed to reconstruct the number by hand.
"""
from __future__ import annotations

from dataclasses import dataclass

import pandas as pd
from sqlalchemy import select
from sqlalchemy.orm import Session

from .config import CATEGORIES
from .models import Course, CourseSkill, Job, JobSkill, SkillRow

_JOB_COLUMNS = ["id", "title_norm", "city_norm", "category", "language", "experience_level"]
_JOB_SKILL_COLUMNS = ["job_id", "skill_id", "evidence", "method"]
_SKILL_COLUMNS = ["skill_id", "esco_label", "esco_group", "label_ar"]
_COURSE_COLUMNS = ["code", "name_en", "name_ar", "level"]
_COURSE_SKILL_COLUMNS = ["course_code", "skill_id", "evidence"]


@dataclass
class Frames:
    """Plain-DataFrame view of the persisted job/skill/course data, pulled
    once via :func:`load_frames` so every scoring function can work on
    in-memory pandas data instead of re-querying the database."""

    jobs: pd.DataFrame
    job_skills: pd.DataFrame
    skills: pd.DataFrame
    courses: pd.DataFrame
    course_skills: pd.DataFrame


def load_frames(session: Session) -> Frames:
    """Pull jobs/job_skills/skills/courses/course_skills out of the database
    into plain pandas DataFrames (one snapshot, no lazy ORM access after)."""
    jobs = pd.DataFrame(
        [
            {
                "id": j.id,
                "title_norm": j.title_norm,
                "city_norm": j.city_norm,
                "category": j.category,
                "language": j.language,
                "experience_level": j.experience_level,
            }
            for j in session.scalars(select(Job)).all()
        ],
        columns=_JOB_COLUMNS,
    )
    job_skills = pd.DataFrame(
        [
            {"job_id": js.job_id, "skill_id": js.skill_id, "evidence": js.evidence, "method": js.method}
            for js in session.scalars(select(JobSkill)).all()
        ],
        columns=_JOB_SKILL_COLUMNS,
    )
    skills = pd.DataFrame(
        [
            {"skill_id": s.skill_id, "esco_label": s.esco_label, "esco_group": s.esco_group, "label_ar": s.label_ar}
            for s in session.scalars(select(SkillRow)).all()
        ],
        columns=_SKILL_COLUMNS,
    )
    courses = pd.DataFrame(
        [
            {"code": c.code, "name_en": c.name_en, "name_ar": c.name_ar, "level": c.level}
            for c in session.scalars(select(Course)).all()
        ],
        columns=_COURSE_COLUMNS,
    )
    course_skills = pd.DataFrame(
        [
            {"course_code": cs.course_code, "skill_id": cs.skill_id, "evidence": cs.evidence}
            for cs in session.scalars(select(CourseSkill)).all()
        ],
        columns=_COURSE_SKILL_COLUMNS,
    )
    return Frames(jobs=jobs, job_skills=job_skills, skills=skills, courses=courses, course_skills=course_skills)


def _filtered_job_ids(frames: Frames, category: str | None, city: str | None) -> tuple[set, int]:
    jobs = frames.jobs
    if category is not None:
        jobs = jobs[jobs["category"] == category]
    if city is not None:
        jobs = jobs[jobs["city_norm"] == city]
    return set(jobs["id"]), len(jobs)


def skill_demand(frames: Frames, category: str | None = None, city: str | None = None) -> pd.DataFrame:
    """Demand of every skill in the taxonomy over the (optionally filtered)
    job set.

        demand(s) = n_jobs_with_skill(s) / n_jobs_total

    ``n_jobs_total`` is the count of jobs left after applying ``category``
    and ``city`` filters (both ``None`` by default, meaning "all jobs").
    Skills that appear in zero of those jobs get ``n_jobs=0, demand=0.0``
    (they are still included in the returned table).

    Returns DataFrame[skill_id, esco_label, n_jobs, demand], sorted by
    demand descending.
    """
    job_ids, n_jobs_total = _filtered_job_ids(frames, category, city)
    js = frames.job_skills[frames.job_skills["job_id"].isin(job_ids)]
    counts = js.groupby("skill_id")["job_id"].nunique().rename("n_jobs").reset_index()

    merged = frames.skills[["skill_id", "esco_label"]].merge(counts, on="skill_id", how="left")
    merged["n_jobs"] = merged["n_jobs"].fillna(0).astype(int)
    merged["demand"] = merged["n_jobs"] / n_jobs_total if n_jobs_total > 0 else 0.0

    return merged.sort_values("demand", ascending=False).reset_index(drop=True)


def curriculum_coverage(frames: Frames) -> tuple[pd.DataFrame, float]:
    """Per-skill curriculum coverage plus the overall coverage index.

    ``covered(s) ∈ {0, 1}`` — 1 if any course teaches skill ``s`` (has a
    ``course_skills`` row for it), with ``covering_courses`` listing which
    course codes teach it.

        coverage_index = Σ demand(s)·covered(s) / Σ demand(s)

    summed over skills with ``demand(s) > 0`` (skills nobody is hiring for
    do not count toward or against curriculum coverage).

    Returns (DataFrame[skill_id, esco_label, demand, covered, covering_courses],
    coverage_index).
    """
    demand = skill_demand(frames)
    covering = (
        frames.course_skills.groupby("skill_id")["course_code"]
        .apply(lambda s: sorted(set(s)))
        .rename("covering_courses")
        .reset_index()
    )
    merged = demand.merge(covering, on="skill_id", how="left")
    merged["covering_courses"] = merged["covering_courses"].apply(
        lambda v: v if isinstance(v, list) else []
    )
    merged["covered"] = merged["covering_courses"].apply(lambda v: 1 if v else 0)

    demanded = merged[merged["demand"] > 0]
    denom = demanded["demand"].sum()
    coverage_index = float((demanded["demand"] * demanded["covered"]).sum() / denom) if denom > 0 else 0.0

    return merged[["skill_id", "esco_label", "demand", "covered", "covering_courses"]], coverage_index


def skill_gaps(frames: Frames) -> pd.DataFrame:
    """Gap ranking: skills the market wants but the curriculum does not
    teach.

        gap(s) = demand(s) · (1 − covered(s))

    Returns DataFrame[skill_id, demand, covered, gap], sorted by gap
    descending.
    """
    coverage, _ = curriculum_coverage(frames)
    gaps = coverage[["skill_id", "demand", "covered"]].copy()
    gaps["gap"] = gaps["demand"] * (1 - gaps["covered"])
    return gaps.sort_values("gap", ascending=False).reset_index(drop=True)


def student_skills(frames: Frames, completed_course_codes: list[str]) -> set[str]:
    """Union of skills taught by every course in ``completed_course_codes``.

    Raises ``ValueError`` if any code is not a known course code.
    """
    known_codes = set(frames.courses["code"])
    unknown = sorted(set(completed_course_codes) - known_codes)
    if unknown:
        raise ValueError(f"Unknown course code(s): {', '.join(unknown)}")

    rows = frames.course_skills[frames.course_skills["course_code"].isin(completed_course_codes)]
    return set(rows["skill_id"])


def _within_category_top10(frames: Frames, category: str) -> pd.DataFrame:
    """Top-10 skills by within-category demand d_c(s) = n_jobs_with_skill_in_category
    / n_jobs_in_category, for a single category."""
    return skill_demand(frames, category=category).head(10)


def category_compatibility(frames: Frames, student_skill_ids: set[str]) -> pd.DataFrame:
    """Per-category compatibility of a student's skill set with market
    demand, excluding the "Other" category.

    For each category, take its top-10 skills by within-category demand
    ``d_c(s)`` (see :func:`skill_demand` with ``category=`` set); then

        compatibility = Σ_{s∈top10} d_c(s)·1[s∈student] / Σ_{s∈top10} d_c(s)

    Categories with zero jobs (denominator would be 0) are skipped.

    Returns DataFrame[category, compatibility, matched_skills, missing_skills],
    where matched/missing_skills are lists of skill_ids from that category's
    top-10.
    """
    rows = []
    for category in CATEGORIES:
        if category == "Other":
            continue
        top10 = _within_category_top10(frames, category)
        top10 = top10[top10["demand"] > 0]
        denom = top10["demand"].sum()
        if denom <= 0:
            continue
        matched = top10[top10["skill_id"].isin(student_skill_ids)]
        missing = top10[~top10["skill_id"].isin(student_skill_ids)]
        compatibility = float(matched["demand"].sum() / denom)
        rows.append(
            {
                "category": category,
                "compatibility": compatibility,
                "matched_skills": list(matched["skill_id"]),
                "missing_skills": list(missing["skill_id"]),
            }
        )
    return pd.DataFrame(rows, columns=["category", "compatibility", "matched_skills", "missing_skills"])


def top_categories(frames: Frames, student_skill_ids: set[str], k: int = 3) -> pd.DataFrame:
    """Top-``k`` categories by :func:`category_compatibility`, descending."""
    compat = category_compatibility(frames, student_skill_ids)
    return compat.sort_values("compatibility", ascending=False).head(k).reset_index(drop=True)


def _n_top10_categories(frames: Frames) -> dict[str, int]:
    """For every skill, how many categories' top-10 (by within-category
    demand) include it."""
    counts: dict[str, int] = {}
    for category in CATEGORIES:
        if category == "Other":
            continue
        top10 = _within_category_top10(frames, category)
        top10 = top10[top10["demand"] > 0]
        for skill_id in top10["skill_id"]:
            counts[skill_id] = counts.get(skill_id, 0) + 1
    return counts


def missing_skill_value(frames: Frames, student_skill_ids: set[str]) -> pd.DataFrame:
    """Value of each skill the student does not already have.

        value(s) = overall_demand(s) · (1 + n_top10_categories(s) / 7)

    where ``n_top10_categories(s)`` is the number of (non-Other) categories
    whose top-10 skills include ``s``.

    ``why`` is a plain-language evidence string, e.g.
    ``"appears in 42/305 jobs (13.8%); top-10 skill for Data and Analytics, Software Development"``
    (the "top-10 skill for ..." clause is omitted if ``n_top10_categories`` is 0).

    Returns DataFrame[skill_id, esco_label, value, why], sorted by value
    descending.
    """
    demand = skill_demand(frames)
    top10_counts = _n_top10_categories(frames)
    top10_categories_by_skill: dict[str, list[str]] = {}
    for category in CATEGORIES:
        if category == "Other":
            continue
        top10 = _within_category_top10(frames, category)
        top10 = top10[top10["demand"] > 0]
        for skill_id in top10["skill_id"]:
            top10_categories_by_skill.setdefault(skill_id, []).append(category)

    n_jobs_total = len(frames.jobs)
    missing = demand[~demand["skill_id"].isin(student_skill_ids)].copy()

    def _value(row) -> float:
        n = top10_counts.get(row["skill_id"], 0)
        return float(row["demand"] * (1 + n / 7))

    def _why(row) -> str:
        pct = row["demand"] * 100
        base = f"appears in {row['n_jobs']}/{n_jobs_total} jobs ({pct:.1f}%)"
        cats = top10_categories_by_skill.get(row["skill_id"], [])
        if cats:
            base += f"; top-10 skill for {', '.join(cats)}"
        return base

    missing["value"] = missing.apply(_value, axis=1)
    missing["why"] = missing.apply(_why, axis=1)
    return (
        missing[["skill_id", "esco_label", "value", "why"]]
        .sort_values("value", ascending=False)
        .reset_index(drop=True)
    )


def top_missing(frames: Frames, student_skill_ids: set[str], k: int = 5) -> pd.DataFrame:
    """Top-``k`` missing skills by :func:`missing_skill_value`, descending."""
    return missing_skill_value(frames, student_skill_ids).head(k).reset_index(drop=True)
