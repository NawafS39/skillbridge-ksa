"""Tiny 6-row labeled fixture with hand-picked TP/FP/FN -> exact P/R/F1.

Row-by-row confusion (predicted vs true skill_ids):
  1 en    true={python,sql}      pred={python,sql}            -> 2 TP, 0 FP, 0 FN
  2 en    true={java}            pred={java,git}               -> 1 TP, 1 FP, 0 FN
  3 ar    true={excel,power-bi}  pred={excel}                  -> 1 TP, 0 FP, 1 FN
  4 ar    true={}                pred={}                       -> 0 TP, 0 FP, 0 FN
  5 mixed true={docker}          pred={}                       -> 0 TP, 0 FP, 1 FN
  6 mixed true={aws,azure}       pred={aws,azure,gcp}          -> 2 TP, 1 FP, 0 FN

Totals: TP=6, FP=2, FN=2 -> precision=6/8=0.75, recall=6/8=0.75, f1=0.75
en:    TP=3, FP=1, FN=0 -> precision=0.75, recall=1.0,  f1=0.8571428571428571
ar:    TP=1, FP=0, FN=1 -> precision=1.0,  recall=0.5,  f1=0.6666666666666666
mixed: TP=2, FP=1, FN=1 -> precision=0.6666666666666666, recall=0.6666666666666666, f1=0.6666666666666666
"""
import pandas as pd
import pytest

from skillbridge.evaluation import evaluate_classification, evaluate_extraction
from skillbridge.extraction import SkillMatch
from skillbridge.taxonomy import load_taxonomy


class FakeExtractor:
    """Returns a canned prediction list per input text, ignoring language."""

    def __init__(self, predictions: dict[str, list[str]]) -> None:
        self._predictions = predictions

    def extract(self, text: str, lang: str) -> list[SkillMatch]:
        return [
            SkillMatch(skill_id=sid, surface=sid, start=0, end=0)
            for sid in self._predictions.get(text, [])
        ]


LABELED_ROWS = [
    {"text": "row1", "language": "en", "true_skills": "python;sql", "true_category": "Software Development"},
    {"text": "row2", "language": "en", "true_skills": "java", "true_category": "Software Development"},
    {"text": "row3", "language": "ar", "true_skills": "excel;power-bi", "true_category": "Data and Analytics"},
    {"text": "row4", "language": "ar", "true_skills": "", "true_category": "Other"},
    {"text": "row5", "language": "mixed", "true_skills": "docker", "true_category": "Cloud and DevOps"},
    {"text": "row6", "language": "mixed", "true_skills": "aws;azure", "true_category": "Cloud and DevOps"},
]

PREDICTIONS = {
    "row1": ["python", "sql"],
    "row2": ["java", "git"],
    "row3": ["excel"],
    "row4": [],
    "row5": [],
    "row6": ["aws", "azure", "gcp"],
}


def _labeled_df() -> pd.DataFrame:
    return pd.DataFrame(LABELED_ROWS)


def _by_language(metrics, language):
    return next(m for m in metrics.per_language if m.language == language)


def test_evaluate_extraction_overall_exact_numbers():
    extractor = FakeExtractor(PREDICTIONS)
    metrics = evaluate_extraction(extractor, _labeled_df())

    assert metrics.n_tp == 6
    assert metrics.n_pred == 8  # 2+2+1+0+0+3
    assert metrics.n_true == 8  # 2+1+2+0+1+2
    assert metrics.precision == pytest.approx(0.75)
    assert metrics.recall == pytest.approx(0.75)
    assert metrics.f1 == pytest.approx(0.75)


def test_evaluate_extraction_per_language_exact_numbers():
    extractor = FakeExtractor(PREDICTIONS)
    metrics = evaluate_extraction(extractor, _labeled_df())

    en = _by_language(metrics, "en")
    assert en.n_tp == 3 and en.n_pred == 4 and en.n_true == 3
    assert en.precision == pytest.approx(0.75)
    assert en.recall == pytest.approx(1.0)
    assert en.f1 == pytest.approx(6 / 7)

    ar = _by_language(metrics, "ar")
    assert ar.n_tp == 1 and ar.n_pred == 1 and ar.n_true == 2
    assert ar.precision == pytest.approx(1.0)
    assert ar.recall == pytest.approx(0.5)
    assert ar.f1 == pytest.approx(2 / 3)

    mixed = _by_language(metrics, "mixed")
    assert mixed.n_tp == 2 and mixed.n_pred == 3 and mixed.n_true == 3
    assert mixed.precision == pytest.approx(2 / 3)
    assert mixed.recall == pytest.approx(2 / 3)
    assert mixed.f1 == pytest.approx(2 / 3)


def test_evaluate_extraction_top_errors_contains_known_fp_and_fn():
    extractor = FakeExtractor(PREDICTIONS)
    metrics = evaluate_extraction(extractor, _labeled_df())

    errors_by_key = {(e.skill_id, e.error_type): e for e in metrics.top_errors}
    assert ("git", "false_positive") in errors_by_key
    assert errors_by_key[("git", "false_positive")].count == 1
    assert errors_by_key[("git", "false_positive")].example_text == "row2"

    assert ("gcp", "false_positive") in errors_by_key
    assert ("power-bi", "false_negative") in errors_by_key
    assert ("docker", "false_negative") in errors_by_key
    assert len(metrics.top_errors) <= 10


def test_evaluate_extraction_handles_empty_true_and_pred():
    extractor = FakeExtractor(PREDICTIONS)
    metrics = evaluate_extraction(extractor, _labeled_df())
    # row4 (true={}, pred={}) must contribute zero to every bucket without
    # raising a division error anywhere.
    assert metrics.precision >= 0.0
    ar = _by_language(metrics, "ar")
    assert ar.n_true == 2  # only row3's 2 true skills; row4 contributes 0


def test_evaluate_classification_accuracy_and_confusion():
    taxonomy = load_taxonomy()
    extractor = FakeExtractor(
        {
            "row1": ["python"],  # -> Software Development (correct)
            "row2": ["sql"],  # -> Data and Analytics (true=Software Development -> wrong)
            "row3": ["excel"],  # -> Data and Analytics (correct)
            "row4": [],  # -> Other (correct)
            "row5": ["docker"],  # -> Cloud and DevOps (correct)
            "row6": ["aws"],  # -> Cloud and DevOps (correct)
        }
    )
    metrics = evaluate_classification(_labeled_df(), taxonomy, extractor=extractor)

    assert metrics.n == 6
    assert metrics.accuracy == pytest.approx(5 / 6)
    assert metrics.labels == [
        "Data and Analytics", "Software Development", "Cybersecurity",
        "Cloud and DevOps", "Networking", "IT Support", "Other",
    ]
    assert len(metrics.confusion_matrix) == 7
    assert sum(sum(r) for r in metrics.confusion_matrix) == 6

    en = _by_language(metrics, "en")
    assert en.n == 2
    assert en.accuracy == pytest.approx(0.5)  # row1 correct, row2 wrong

    per_cat = metrics.per_category
    assert set(per_cat["category"]) == set(metrics.labels)
    assert int(per_cat.loc[per_cat["category"] == "Cloud and DevOps", "support"].iloc[0]) == 2
