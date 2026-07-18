import csv
import json

import pytest

from skillbridge.ingestion import load_curriculum, load_jobs


JOB_COLUMNS = ["job_id", "title", "company", "city", "description", "experience", "posted_date", "source", "language"]


def _write_jobs_csv(path, rows):
    with open(path, "w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=JOB_COLUMNS)
        writer.writeheader()
        for row in rows:
            writer.writerow(row)


def _job_row(**overrides):
    row = {
        "job_id": "job-1",
        "title": "Data Analyst",
        "company": "Acme",
        "city": "Riyadh",
        "description": "Analyze data using SQL.",
        "experience": "1-3 years",
        "posted_date": "2026-01-01",
        "source": "sample_a",
        "language": "en",
    }
    row.update(overrides)
    return row


def test_load_jobs_from_csv(tmp_path):
    path = tmp_path / "jobs.csv"
    _write_jobs_csv(path, [_job_row(), _job_row(job_id="job-2", title="Data Engineer")])
    df = load_jobs(path)
    assert len(df) == 2
    assert set(JOB_COLUMNS).issubset(df.columns)


def test_load_jobs_from_json(tmp_path):
    path = tmp_path / "jobs.json"
    records = [_job_row(), _job_row(job_id="job-2", title="Data Engineer")]
    with open(path, "w", encoding="utf-8") as f:
        json.dump(records, f)
    df = load_jobs(path)
    assert len(df) == 2


def test_load_jobs_skips_rows_missing_title_or_description(tmp_path):
    path = tmp_path / "jobs.csv"
    rows = [
        _job_row(job_id="job-1"),
        _job_row(job_id="job-2", title=""),
        _job_row(job_id="job-3", description=""),
        _job_row(job_id="job-4"),
    ]
    _write_jobs_csv(path, rows)
    df = load_jobs(path)
    assert len(df) == 2
    assert set(df["job_id"]) == {"job-1", "job-4"}


def test_load_jobs_missing_required_column_raises(tmp_path):
    path = tmp_path / "jobs.csv"
    with open(path, "w", encoding="utf-8", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(["job_id", "title"])
        writer.writerow(["job-1", "Data Analyst"])
    with pytest.raises(ValueError):
        load_jobs(path)


def test_load_jobs_unsupported_extension_raises(tmp_path):
    path = tmp_path / "jobs.txt"
    path.write_text("not real data")
    with pytest.raises(ValueError):
        load_jobs(path)


def test_load_curriculum_valid(tmp_path):
    path = tmp_path / "curriculum.json"
    data = {
        "program": {"name_en": "B.Sc. IT", "name_ar": "بكالوريوس", "institution": "Sample U"},
        "courses": [
            {
                "code": "IT101",
                "name_en": "Intro to Programming",
                "name_ar": "مقدمة",
                "description_en": "Python basics",
                "description_ar": "اساسيات بايثون",
                "level": 1,
            }
        ],
    }
    path.write_text(json.dumps(data), encoding="utf-8")
    loaded = load_curriculum(path)
    assert loaded["program"]["name_en"] == "B.Sc. IT"
    assert len(loaded["courses"]) == 1


def test_load_curriculum_missing_program_key_raises(tmp_path):
    path = tmp_path / "curriculum.json"
    data = {"program": {"name_en": "X"}, "courses": []}
    path.write_text(json.dumps(data), encoding="utf-8")
    with pytest.raises(ValueError):
        load_curriculum(path)


def test_load_curriculum_missing_course_key_raises(tmp_path):
    path = tmp_path / "curriculum.json"
    data = {
        "program": {"name_en": "X", "name_ar": "س", "institution": "Y"},
        "courses": [{"code": "IT101", "name_en": "A"}],
    }
    path.write_text(json.dumps(data), encoding="utf-8")
    with pytest.raises(ValueError):
        load_curriculum(path)
