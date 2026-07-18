"""End-to-end test: run the real pipeline against the committed sample data
into a throwaway tmp DB, then exercise scoring/recommend/evaluation on top of
it exactly as the dashboard and CLI scripts would.
"""
from __future__ import annotations

import pytest

from skillbridge.config import SAMPLE_DIR
from skillbridge.db import get_engine, session_scope
from skillbridge.evaluation import evaluate_classification, evaluate_extraction
from skillbridge.extraction import KeywordSkillExtractor
from skillbridge.pipeline import run_pipeline
from skillbridge.recommend import recommend_for_student
from skillbridge.scoring import curriculum_coverage, load_frames
from skillbridge.taxonomy import build_alias_index, load_aliases, load_taxonomy

import pandas as pd


@pytest.mark.e2e
def test_end_to_end(tmp_path):
    db_path = tmp_path / "skillbridge_e2e.db"

    # --- pipeline: load -> clean -> dedupe -> extract -> classify -> persist ---
    report = run_pipeline(
        SAMPLE_DIR / "jobs.csv",
        SAMPLE_DIR / "curriculum.json",
        db_path=db_path,
    )
    assert report.n_jobs >= 300

    engine = get_engine(db_path)
    with session_scope(engine) as session:
        frames = load_frames(session)

    # --- curriculum coverage ---
    _, coverage_index = curriculum_coverage(frames)
    assert 0.0 < coverage_index < 1.0

    # --- explainable recommendation for a student who has completed 4 courses ---
    rec = recommend_for_student(frames, ["IT101", "IT102", "IT201", "IT202"])
    assert len(rec.top_categories) == 3
    assert len(rec.top_missing_skills) == 5
    assert all(rec.top_missing_skills["why"].str.len() > 0)
    assert len(rec.explanations) == len(rec.top_categories) + len(rec.top_missing_skills)
    assert all(len(s) > 0 for s in rec.explanations)

    # --- extraction + classification evaluation on the hand-labeled set ---
    labeled_df = pd.read_csv(SAMPLE_DIR / "labeled_eval.csv", dtype=str, keep_default_na=False)
    taxonomy = load_taxonomy()
    aliases = load_aliases(taxonomy=taxonomy)
    alias_index = build_alias_index(taxonomy, aliases)
    extractor = KeywordSkillExtractor(alias_index)

    extraction = evaluate_extraction(extractor, labeled_df)
    assert extraction.f1 > 0.6

    classification = evaluate_classification(labeled_df, taxonomy, extractor=extractor)
    assert classification.accuracy > 0.6
