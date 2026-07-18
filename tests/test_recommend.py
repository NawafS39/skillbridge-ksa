import pandas as pd

from skillbridge.recommend import recommend_for_student
from skillbridge.scoring import Frames

# Same hand-computed fixture as tests/test_scoring.py (5 jobs, 3 courses, 5
# skills) -- duplicated here (rather than imported) because `tests/` is not
# a package.
_SKILLS = [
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

_JOBS = [
    {"id": 1, "title_norm": "", "city_norm": "Riyadh", "category": "Data and Analytics", "language": "en", "experience_level": "mid"},
    {"id": 2, "title_norm": "", "city_norm": "Riyadh", "category": "Data and Analytics", "language": "en", "experience_level": "mid"},
    {"id": 3, "title_norm": "", "city_norm": "Jeddah", "category": "Software Development", "language": "en", "experience_level": "mid"},
    {"id": 4, "title_norm": "", "city_norm": "Jeddah", "category": "Software Development", "language": "en", "experience_level": "mid"},
    {"id": 5, "title_norm": "", "city_norm": "Riyadh", "category": "Other", "language": "en", "experience_level": "mid"},
]

_JOB_SKILLS = [
    {"job_id": 1, "skill_id": "sql", "evidence": "SQL", "method": "keyword"},
    {"job_id": 1, "skill_id": "excel", "evidence": "Excel", "method": "keyword"},
    {"job_id": 2, "skill_id": "sql", "evidence": "SQL", "method": "keyword"},
    {"job_id": 2, "skill_id": "python", "evidence": "Python", "method": "keyword"},
    {"job_id": 3, "skill_id": "python", "evidence": "Python", "method": "keyword"},
    {"job_id": 3, "skill_id": "git", "evidence": "Git", "method": "keyword"},
    {"job_id": 4, "skill_id": "python", "evidence": "Python", "method": "keyword"},
    {"job_id": 5, "skill_id": "project-management", "evidence": "Project Management", "method": "keyword"},
]

_COURSES = [
    {"code": "C1", "name_en": "Course 1", "name_ar": "", "level": 1},
    {"code": "C2", "name_en": "Course 2", "name_ar": "", "level": 1},
    {"code": "C3", "name_en": "Course 3", "name_ar": "", "level": 1},
]

_COURSE_SKILLS = [
    {"course_code": "C1", "skill_id": "python", "evidence": "Python"},
    {"course_code": "C1", "skill_id": "sql", "evidence": "SQL"},
    {"course_code": "C2", "skill_id": "git", "evidence": "Git"},
    {"course_code": "C3", "skill_id": "excel", "evidence": "Excel"},
]


def fixture_frames() -> Frames:
    return Frames(
        jobs=pd.DataFrame(_JOBS),
        job_skills=pd.DataFrame(_JOB_SKILLS),
        skills=pd.DataFrame(_SKILLS),
        courses=pd.DataFrame(_COURSES),
        course_skills=pd.DataFrame(_COURSE_SKILLS),
    )


def test_recommend_for_student_student_skills():
    rec = recommend_for_student(fixture_frames(), ["C1", "C2"])
    assert rec.student_skill_ids == {"python", "sql", "git"}


def test_recommend_top_categories_shape_and_order():
    rec = recommend_for_student(fixture_frames(), ["C1", "C2"])
    assert list(rec.top_categories["category"]) == ["Software Development", "Data and Analytics"]
    assert rec.top_categories.iloc[0]["compatibility"] == 1.0
    assert rec.top_categories.iloc[1]["compatibility"] == 0.75


def test_recommend_top_missing_excludes_student_held_skills():
    rec = recommend_for_student(fixture_frames(), ["C1", "C2"])
    student = rec.student_skill_ids
    assert not (set(rec.top_missing_skills["skill_id"]) & student)
    assert list(rec.top_missing_skills["skill_id"]) == ["excel", "project-management"]


def test_recommend_explanations_reference_real_counts():
    rec = recommend_for_student(fixture_frames(), ["C1", "C2"])
    # one explanation sentence per category row + per missing-skill row
    assert len(rec.explanations) == len(rec.top_categories) + len(rec.top_missing_skills)

    # Software Development is a 100% match (2/2 top-in-demand skills matched)
    sd_sentence = next(s for s in rec.explanations if "Software Development" in s)
    assert "100%" in sd_sentence
    assert "2 of the top 2" in sd_sentence

    # Data and Analytics is a 75% match (2/3 top-in-demand skills matched)
    da_sentence = next(s for s in rec.explanations if "Data and Analytics" in s)
    assert "75%" in da_sentence
    assert "2 of the top 3" in da_sentence

    # the missing-skill explanation for excel must cite its "why" evidence verbatim
    excel_row = rec.top_missing_skills[rec.top_missing_skills["skill_id"] == "excel"].iloc[0]
    excel_sentence = next(s for s in rec.explanations if excel_row["why"] in s)
    assert excel_sentence


def test_recommend_arabic_label_in_parentheses():
    rec = recommend_for_student(fixture_frames(), ["C1", "C2"])
    # excel's label_ar in the fixture is "إكسل" -- must appear parenthetically
    # somewhere an explanation mentions the excel skill (category-missing list
    # or the missing-skill recommendation sentence).
    assert any("(إكسل)" in s for s in rec.explanations)
