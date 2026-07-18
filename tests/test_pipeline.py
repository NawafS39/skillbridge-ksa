from sqlalchemy import select

from skillbridge.config import SAMPLE_DIR
from skillbridge.db import get_engine, session_scope
from skillbridge.models import Job, JobSkill
from skillbridge.pipeline import run_pipeline
from skillbridge.taxonomy import load_aliases


def test_run_pipeline_on_sample_data(tmp_path):
    db_path = tmp_path / "skillbridge_test.db"
    report = run_pipeline(
        SAMPLE_DIR / "jobs.csv",
        SAMPLE_DIR / "curriculum.json",
        db_path=db_path,
    )

    assert report.n_deduped >= 300
    assert report.n_jobs >= 300
    assert report.n_courses == 12

    aliases = load_aliases()
    assert len(aliases) >= 40

    engine = get_engine(db_path)
    with session_scope(engine) as session:
        jobs = session.scalars(select(Job)).all()
        assert len(jobs) == report.n_jobs
        assert all(j.category for j in jobs)

        job_ids_with_skills = {
            row[0] for row in session.execute(select(JobSkill.job_id).distinct())
        }
        jobs_with_skill_ratio = len(job_ids_with_skills) / len(jobs)
        assert jobs_with_skill_ratio >= 0.8
