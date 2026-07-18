"""Evaluation of extraction and classification against the hand-labeled
``data/sample/labeled_eval.csv`` set (see plan 02 §3/§4).
"""
from __future__ import annotations

from dataclasses import dataclass, field

import pandas as pd
from sklearn.metrics import confusion_matrix, precision_recall_fscore_support

from .classification import classify_job
from .cleaning import normalize_title
from .config import CATEGORIES
from .extraction import SkillExtractor
from .taxonomy import Skill, build_alias_index, load_aliases


def _true_skill_set(raw: str) -> set[str]:
    if not raw or (isinstance(raw, float)):
        return set()
    return {s.strip() for s in str(raw).split(";") if s.strip()}


@dataclass
class LanguageExtractionMetrics:
    language: str
    precision: float
    recall: float
    f1: float
    n_true: int
    n_pred: int
    n_tp: int


@dataclass
class ErrorPattern:
    skill_id: str
    error_type: str  # "false_positive" or "false_negative"
    count: int
    example_text: str


@dataclass
class ExtractionMetrics:
    precision: float
    recall: float
    f1: float
    n_true: int
    n_pred: int
    n_tp: int
    per_language: list[LanguageExtractionMetrics]
    top_errors: list[ErrorPattern]


def _prf(n_tp: int, n_pred: int, n_true: int) -> tuple[float, float, float]:
    precision = n_tp / n_pred if n_pred else 0.0
    recall = n_tp / n_true if n_true else 0.0
    f1 = (2 * precision * recall / (precision + recall)) if (precision + recall) else 0.0
    return precision, recall, f1


def evaluate_extraction(extractor: SkillExtractor, labeled_df: pd.DataFrame) -> ExtractionMetrics:
    """Micro precision/recall/F1 of ``extractor`` over (row, skill_id) pairs
    against ``labeled_df``'s ``true_skills`` column, plus a per-language
    (ar/en/mixed) breakdown and the top-10 most common extraction errors
    (false positives and false negatives, by skill_id, with one example
    snippet each).
    """
    counts: dict[str, dict[str, int]] = {}
    # error_key -> (skill_id, error_type) -> [count, example_text]
    errors: dict[tuple[str, str], list] = {}

    for _, row in labeled_df.iterrows():
        text = row["text"]
        language = row["language"]
        true_skills = _true_skill_set(row["true_skills"])
        pred_skills = {m.skill_id for m in extractor.extract(text, language)}

        tp = true_skills & pred_skills
        fp = pred_skills - true_skills
        fn = true_skills - pred_skills

        bucket = counts.setdefault(
            language, {"n_tp": 0, "n_pred": 0, "n_true": 0}
        )
        bucket["n_tp"] += len(tp)
        bucket["n_pred"] += len(pred_skills)
        bucket["n_true"] += len(true_skills)

        overall = counts.setdefault("__overall__", {"n_tp": 0, "n_pred": 0, "n_true": 0})
        overall["n_tp"] += len(tp)
        overall["n_pred"] += len(pred_skills)
        overall["n_true"] += len(true_skills)

        for skill_id in fp:
            key = (skill_id, "false_positive")
            entry = errors.setdefault(key, [0, text])
            entry[0] += 1
        for skill_id in fn:
            key = (skill_id, "false_negative")
            entry = errors.setdefault(key, [0, text])
            entry[0] += 1

    overall = counts.pop("__overall__")
    precision, recall, f1 = _prf(overall["n_tp"], overall["n_pred"], overall["n_true"])

    per_language = []
    for language in sorted(counts):
        b = counts[language]
        p, r, f = _prf(b["n_tp"], b["n_pred"], b["n_true"])
        per_language.append(
            LanguageExtractionMetrics(
                language=language, precision=p, recall=r, f1=f,
                n_true=b["n_true"], n_pred=b["n_pred"], n_tp=b["n_tp"],
            )
        )

    top_errors = sorted(
        (
            ErrorPattern(skill_id=sid, error_type=etype, count=entry[0], example_text=entry[1])
            for (sid, etype), entry in errors.items()
        ),
        key=lambda e: e.count,
        reverse=True,
    )[:10]

    return ExtractionMetrics(
        precision=precision, recall=recall, f1=f1,
        n_true=overall["n_true"], n_pred=overall["n_pred"], n_tp=overall["n_tp"],
        per_language=per_language, top_errors=top_errors,
    )


@dataclass
class LanguageAccuracy:
    language: str
    accuracy: float
    n: int


@dataclass
class ClassificationMetrics:
    accuracy: float
    n: int
    per_language: list[LanguageAccuracy]
    labels: list[str]
    confusion_matrix: list[list[int]]
    per_category: pd.DataFrame
    y_true: list[str] = field(default_factory=list)
    y_pred: list[str] = field(default_factory=list)


def evaluate_classification(
    labeled_df: pd.DataFrame,
    taxonomy: dict[str, Skill],
    extractor: SkillExtractor | None = None,
) -> ClassificationMetrics:
    """Run extraction + rule-based classification on every row of
    ``labeled_df`` (using ``title_norm = normalize_title(text)`` since the
    labeled set has no separate title field) and score the predicted
    category against ``true_category``: accuracy overall + per language,
    plus a full per-category confusion matrix and
    precision/recall/F1/support (via sklearn).

    ``extractor`` defaults to a :class:`~skillbridge.extraction.KeywordSkillExtractor`
    built from ``taxonomy`` and the default Saudi alias table -- pass one
    explicitly (e.g. a fake) for isolated unit testing.
    """
    if extractor is None:
        from .extraction import KeywordSkillExtractor

        aliases = load_aliases(taxonomy=taxonomy)
        alias_index = build_alias_index(taxonomy, aliases)
        extractor = KeywordSkillExtractor(alias_index)

    y_true: list[str] = []
    y_pred: list[str] = []
    languages: list[str] = []

    for _, row in labeled_df.iterrows():
        text = row["text"]
        title_norm = normalize_title(text)
        matches = extractor.extract(text, row["language"])
        skill_ids = [m.skill_id for m in matches]
        category, _reason = classify_job(title_norm, skill_ids, taxonomy)

        y_true.append(row["true_category"])
        y_pred.append(category)
        languages.append(row["language"])

    n = len(y_true)
    n_correct = sum(1 for t, p in zip(y_true, y_pred) if t == p)
    accuracy = n_correct / n if n else 0.0

    per_language = []
    for language in sorted(set(languages)):
        idx = [i for i, lang in enumerate(languages) if lang == language]
        n_lang = len(idx)
        n_lang_correct = sum(1 for i in idx if y_true[i] == y_pred[i])
        per_language.append(
            LanguageAccuracy(
                language=language,
                accuracy=(n_lang_correct / n_lang if n_lang else 0.0),
                n=n_lang,
            )
        )

    cm = confusion_matrix(y_true, y_pred, labels=CATEGORIES)
    precision, recall, f1, support = precision_recall_fscore_support(
        y_true, y_pred, labels=CATEGORIES, zero_division=0
    )
    per_category = pd.DataFrame(
        {
            "category": CATEGORIES,
            "precision": precision,
            "recall": recall,
            "f1": f1,
            "support": support,
        }
    )

    return ClassificationMetrics(
        accuracy=accuracy,
        n=n,
        per_language=per_language,
        labels=list(CATEGORIES),
        confusion_matrix=cm.tolist(),
        per_category=per_category,
        y_true=y_true,
        y_pred=y_pred,
    )
