"""Hand-computed fixture: 5 jobs, 3 courses, 5 skills.

Jobs:
  job1 (Data and Analytics): sql, excel
  job2 (Data and Analytics): sql, python
  job3 (Software Development): python, git
  job4 (Software Development): python
  job5 (Other): project-management

Courses:
  C1 teaches python, sql
  C2 teaches git
  C3 teaches excel
  (project-management is taught by no course)

All expected numbers below were computed by hand against the formulas in
skillbridge/scoring.py's docstrings.
"""
import math

import pandas as pd
import pytest

from skillbridge.scoring import (
    Frames,
    category_compatibility,
    curriculum_coverage,
    missing_skill_value,
    skill_demand,
    skill_gaps,
    student_skills,
    top_categories,
    top_missing,
)

SKILLS = [
    {"skill_id": "sql", "esco_label": "SQL", "esco_group": "databases", "label_ar": "إس كيو إل"},
    {"skill_id": "excel", "esco_label": "Microsoft Excel", "esco_group": "data science and analytics", "label_ar": "إكسل"},
    {"skill_id": "python", "esco_label": "Python", "esco_group": "programming languages", "label_ar": "بايثون"},
    {"skill_id": "git", "esco_label": "Git", "esco_group": "software engineering practices", "label_ar": "جيت"},
    {
        "skill_id": "project-management",
        "esco_label": "Project Management",
        "esco_group": "business and management",
        "label_ar": "إدارة المشاريع",
    },
]

JOBS = [
    {"id": 1, "title_norm": "", "city_norm": "Riyadh", "category": "Data and Analytics", "language": "en", "experience_level": "mid"},
    {"id": 2, "title_norm": "", "city_norm": "Riyadh", "category": "Data and Analytics", "language": "en", "experience_level": "mid"},
    {"id": 3, "title_norm": "", "city_norm": "Jeddah", "category": "Software Development", "language": "en", "experience_level": "mid"},
    {"id": 4, "title_norm": "", "city_norm": "Jeddah", "category": "Software Development", "language": "en", "experience_level": "mid"},
    {"id": 5, "title_norm": "", "city_norm": "Riyadh", "category": "Other", "language": "en", "experience_level": "mid"},
]

JOB_SKILLS = [
    {"job_id": 1, "skill_id": "sql", "evidence": "SQL", "method": "keyword"},
    {"job_id": 1, "skill_id": "excel", "evidence": "Excel", "method": "keyword"},
    {"job_id": 2, "skill_id": "sql", "evidence": "SQL", "method": "keyword"},
    {"job_id": 2, "skill_id": "python", "evidence": "Python", "method": "keyword"},
    {"job_id": 3, "skill_id": "python", "evidence": "Python", "method": "keyword"},
    {"job_id": 3, "skill_id": "git", "evidence": "Git", "method": "keyword"},
    {"job_id": 4, "skill_id": "python", "evidence": "Python", "method": "keyword"},
    {"job_id": 5, "skill_id": "project-management", "evidence": "Project Management", "method": "keyword"},
]

COURSES = [
    {"code": "C1", "name_en": "Course 1", "name_ar": "", "level": 1},
    {"code": "C2", "name_en": "Course 2", "name_ar": "", "level": 1},
    {"code": "C3", "name_en": "Course 3", "name_ar": "", "level": 1},
]

COURSE_SKILLS = [
    {"course_code": "C1", "skill_id": "python", "evidence": "Python"},
    {"course_code": "C1", "skill_id": "sql", "evidence": "SQL"},
    {"course_code": "C2", "skill_id": "git", "evidence": "Git"},
    {"course_code": "C3", "skill_id": "excel", "evidence": "Excel"},
]


def fixture_frames() -> Frames:
    return Frames(
        jobs=pd.DataFrame(JOBS),
        job_skills=pd.DataFrame(JOB_SKILLS),
        skills=pd.DataFrame(SKILLS),
        courses=pd.DataFrame(COURSES),
        course_skills=pd.DataFrame(COURSE_SKILLS),
    )


def _demand_of(df: pd.DataFrame, skill_id: str) -> float:
    return float(df.loc[df["skill_id"] == skill_id, "demand"].iloc[0])


def test_skill_demand_no_filter():
    frames = fixture_frames()
    demand = skill_demand(frames)
    assert set(demand["skill_id"]) == {"sql", "excel", "python", "git", "project-management"}
    assert _demand_of(demand, "sql") == pytest.approx(0.4)
    assert _demand_of(demand, "excel") == pytest.approx(0.2)
    assert _demand_of(demand, "python") == pytest.approx(0.6)
    assert _demand_of(demand, "git") == pytest.approx(0.2)
    assert _demand_of(demand, "project-management") == pytest.approx(0.2)
    n_jobs = {
        "sql": 2, "excel": 1, "python": 3, "git": 1, "project-management": 1,
    }
    for skill_id, expected_n in n_jobs.items():
        assert int(demand.loc[demand["skill_id"] == skill_id, "n_jobs"].iloc[0]) == expected_n
    # sorted descending by demand
    assert list(demand["demand"]) == sorted(demand["demand"], reverse=True)


def test_skill_demand_category_filter():
    frames = fixture_frames()
    demand = skill_demand(frames, category="Data and Analytics")
    # 2 jobs in category: job1 (sql, excel), job2 (sql, python)
    assert _demand_of(demand, "sql") == pytest.approx(1.0)
    assert _demand_of(demand, "excel") == pytest.approx(0.5)
    assert _demand_of(demand, "python") == pytest.approx(0.5)
    assert _demand_of(demand, "git") == pytest.approx(0.0)


def test_skill_demand_city_filter():
    frames = fixture_frames()
    demand = skill_demand(frames, city="Riyadh")
    # Riyadh jobs: job1 (sql, excel), job2 (sql, python), job5 (project-management) -> 3 jobs
    assert _demand_of(demand, "sql") == pytest.approx(2 / 3)
    assert _demand_of(demand, "project-management") == pytest.approx(1 / 3)
    assert _demand_of(demand, "git") == pytest.approx(0.0)


def test_curriculum_coverage_exact_numbers():
    frames = fixture_frames()
    coverage, coverage_index = curriculum_coverage(frames)

    covered = dict(zip(coverage["skill_id"], coverage["covered"]))
    assert covered == {"sql": 1, "excel": 1, "python": 1, "git": 1, "project-management": 0}

    courses_by_skill = dict(zip(coverage["skill_id"], coverage["covering_courses"]))
    assert courses_by_skill["sql"] == ["C1"]
    assert courses_by_skill["python"] == ["C1"]
    assert courses_by_skill["git"] == ["C2"]
    assert courses_by_skill["excel"] == ["C3"]
    assert courses_by_skill["project-management"] == []

    # Σ demand*covered = 0.4+0.2+0.6+0.2+0 = 1.4; Σ demand = 1.6 -> 0.875
    assert coverage_index == pytest.approx(1.4 / 1.6)
    assert coverage_index == pytest.approx(0.875)


def test_skill_gaps_exact_numbers():
    frames = fixture_frames()
    gaps = skill_gaps(frames)
    gap_by_skill = dict(zip(gaps["skill_id"], gaps["gap"]))
    assert gap_by_skill["project-management"] == pytest.approx(0.2)
    assert gap_by_skill["sql"] == pytest.approx(0.0)
    assert gap_by_skill["excel"] == pytest.approx(0.0)
    assert gap_by_skill["python"] == pytest.approx(0.0)
    assert gap_by_skill["git"] == pytest.approx(0.0)
    # sorted desc: the only skill with a nonzero gap must come first
    assert gaps.iloc[0]["skill_id"] == "project-management"


def test_student_skills_union_of_completed_courses():
    frames = fixture_frames()
    skills = student_skills(frames, ["C1", "C2"])
    assert skills == {"python", "sql", "git"}


def test_student_skills_unknown_course_raises():
    frames = fixture_frames()
    with pytest.raises(ValueError, match="C9"):
        student_skills(frames, ["C1", "C9"])


def test_category_compatibility_exact_numbers():
    frames = fixture_frames()
    student = {"python", "sql", "git"}
    compat = category_compatibility(frames, student)

    assert "Other" not in set(compat["category"])

    da_row = compat[compat["category"] == "Data and Analytics"].iloc[0]
    # top10 = sql(1.0), excel(0.5), python(0.5); matched = sql, python -> 1.5/2.0
    assert da_row["compatibility"] == pytest.approx(0.75)
    assert set(da_row["matched_skills"]) == {"sql", "python"}
    assert set(da_row["missing_skills"]) == {"excel"}

    sd_row = compat[compat["category"] == "Software Development"].iloc[0]
    # top10 = python(1.0), git(0.5); both matched -> 1.5/1.5
    assert sd_row["compatibility"] == pytest.approx(1.0)
    assert set(sd_row["matched_skills"]) == {"python", "git"}
    assert sd_row["missing_skills"] == []


def test_top_categories_sorted_desc():
    frames = fixture_frames()
    student = {"python", "sql", "git"}
    top = top_categories(frames, student, k=3)
    assert list(top["category"]) == ["Software Development", "Data and Analytics"]
    assert list(top["compatibility"]) == pytest.approx([1.0, 0.75])


def test_missing_skill_value_exact_numbers():
    frames = fixture_frames()
    student = {"python", "sql", "git"}
    missing = missing_skill_value(frames, student)

    assert set(missing["skill_id"]) == {"excel", "project-management"}

    excel_row = missing[missing["skill_id"] == "excel"].iloc[0]
    # 0.2 * (1 + 1/7) -- excel is in DA's top10 only
    assert excel_row["value"] == pytest.approx(0.2 * (1 + 1 / 7))
    assert "appears in 1/5 jobs (20.0%)" in excel_row["why"]
    assert "Data and Analytics" in excel_row["why"]
    assert "Software Development" not in excel_row["why"]

    pm_row = missing[missing["skill_id"] == "project-management"].iloc[0]
    # 0.2 * (1 + 0/7) -- not in any category's top10
    assert pm_row["value"] == pytest.approx(0.2)
    assert "appears in 1/5 jobs (20.0%)" in pm_row["why"]
    assert "top-10 skill for" not in pm_row["why"]


def test_top_missing_sorted_desc_and_excludes_student_skills():
    frames = fixture_frames()
    student = {"python", "sql", "git"}
    top = top_missing(frames, student, k=5)
    assert list(top["skill_id"]) == ["excel", "project-management"]
    assert not (set(top["skill_id"]) & student)
