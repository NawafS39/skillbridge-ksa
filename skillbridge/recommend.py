"""Explainable, per-student recommendations built directly on top of
:mod:`skillbridge.scoring` — every number quoted in an explanation sentence
comes straight from the returned DataFrames, so a recommendation can always
be reproduced by hand from ``Recommendation.top_categories`` /
``Recommendation.top_missing_skills``.
"""
from __future__ import annotations

from dataclasses import dataclass

import pandas as pd

from .scoring import Frames, student_skills, top_categories, top_missing


@dataclass
class Recommendation:
    student_skill_ids: set[str]
    top_categories: pd.DataFrame
    top_missing_skills: pd.DataFrame
    explanations: list[str]


def _skill_label(frames: Frames, skill_id: str) -> str:
    """"skill_id" formatted as "English label (Arabic label)", falling back
    to the skill_id itself when the label lookup fails, and omitting the
    parenthetical when there is no Arabic label."""
    row = frames.skills[frames.skills["skill_id"] == skill_id]
    if row.empty:
        return skill_id
    esco_label = row.iloc[0]["esco_label"]
    label_ar = row.iloc[0]["label_ar"]
    if label_ar:
        return f"{esco_label} ({label_ar})"
    return esco_label


def _labels(frames: Frames, skill_ids: list[str]) -> str:
    return ", ".join(_skill_label(frames, sid) for sid in skill_ids)


def recommend_for_student(frames: Frames, completed_course_codes: list[str]) -> Recommendation:
    """Build a full, explainable recommendation for a student who has
    completed ``completed_course_codes``.

    Combines the top-3 category matches (:func:`skillbridge.scoring.top_categories`)
    and the top-5 highest-value missing skills (:func:`skillbridge.scoring.top_missing`)
    into one :class:`Recommendation`, with one plain-language explanation
    sentence per row citing the evidence (counts, demand %, covering
    courses) already present in those two DataFrames.
    """
    student_ids = student_skills(frames, completed_course_codes)
    categories = top_categories(frames, student_ids, k=3)
    missing = top_missing(frames, student_ids, k=5)

    explanations: list[str] = []

    for _, row in categories.iterrows():
        pct = row["compatibility"] * 100
        matched = row["matched_skills"]
        missing_skills = row["missing_skills"]
        n_top = len(matched) + len(missing_skills)
        sentence = (
            f"Your skills are a {pct:.0f}% match for {row['category']} jobs, based on "
            f"{len(matched)} of the top {n_top} in-demand skills in that category"
        )
        if matched:
            sentence += f" ({_labels(frames, matched)})"
        sentence += "."
        if missing_skills:
            sentence += f" You are missing: {_labels(frames, missing_skills)}."
        explanations.append(sentence)

    for _, row in missing.iterrows():
        label = _skill_label(frames, row["skill_id"])
        sentence = f"Consider learning {label}: {row['why']}."
        explanations.append(sentence)

    return Recommendation(
        student_skill_ids=student_ids,
        top_categories=categories,
        top_missing_skills=missing,
        explanations=explanations,
    )
