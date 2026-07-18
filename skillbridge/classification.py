"""Rule-based job category classification."""
from __future__ import annotations

from .cleaning import normalize_text
from .config import CATEGORIES
from .taxonomy import Skill

# esco_group -> {category: weight}. "databases" counts toward Data and
# Analytics at full weight and Software Development at half weight.
GROUP_CATEGORY_WEIGHTS: dict[str, dict[str, float]] = {
    "data science and analytics": {"Data and Analytics": 1.0},
    "databases": {"Data and Analytics": 1.0, "Software Development": 0.5},
    "programming languages": {"Software Development": 1.0},
    "software engineering practices": {"Software Development": 1.0},
    "security": {"Cybersecurity": 1.0},
    "cloud and infrastructure": {"Cloud and DevOps": 1.0},
    "networking": {"Networking": 1.0},
    "support and operations": {"IT Support": 1.0},
    "business and management": {"Other": 1.0},
}

# category -> AR+EN title keywords worth +3 each (first hit per category).
TITLE_KEYWORDS: dict[str, list[str]] = {
    "Data and Analytics": ["محلل بيانات", "بيانات", "data analyst", "data"],
    "Software Development": ["مطور", "مهندس برمجيات", "برمجيات", "software", "developer"],
    "Cybersecurity": ["أمن", "سيبراني", "security", "cyber"],
    "Cloud and DevOps": ["سحاب", "devops", "cloud"],
    "Networking": ["شبكات", "network"],
    "IT Support": ["دعم", "help desk", "support"],
}

_TITLE_KEYWORDS_NORM: dict[str, list[str]] = {
    cat: [normalize_text(kw) for kw in kws] for cat, kws in TITLE_KEYWORDS.items()
}


def classify_job(
    title_norm: str, skill_ids: list[str], taxonomy: dict[str, Skill]
) -> tuple[str, str]:
    """Rule-based (category, reason) for a job given its normalized title
    and the skill_ids extracted from it."""
    scores: dict[str, float] = {c: 0.0 for c in CATEGORIES}
    title_hits: dict[str, str] = {}

    for cat, keywords in _TITLE_KEYWORDS_NORM.items():
        for raw_kw, kw in zip(TITLE_KEYWORDS[cat], keywords):
            if kw and kw in title_norm:
                scores[cat] += 3
                title_hits[cat] = raw_kw
                break

    skill_contribution: dict[str, list[str]] = {c: [] for c in CATEGORIES}
    for sid in skill_ids:
        skill = taxonomy.get(sid)
        if skill is None:
            continue
        weights = GROUP_CATEGORY_WEIGHTS.get(skill.esco_group, {})
        for cat, w in weights.items():
            scores[cat] += w
            skill_contribution[cat].append(sid)

    best_cat = "Other"
    best_score = -1.0
    for cat in CATEGORIES:
        if scores[cat] > best_score:
            best_score = scores[cat]
            best_cat = cat

    if best_score <= 0:
        best_cat = "Other"
        reason = "no signals matched; defaulted to Other"
        return best_cat, reason

    parts: list[str] = []
    if best_cat in title_hits:
        parts.append(f"title matched '{title_hits[best_cat]}' (+3)")
    contributing = skill_contribution.get(best_cat, [])
    if contributing:
        skill_score = sum(
            GROUP_CATEGORY_WEIGHTS[taxonomy[sid].esco_group][best_cat] for sid in contributing
        )
        parts.append(f"skills: {', '.join(contributing)} (+{skill_score:g})")
    reason = "; ".join(parts) if parts else "no signals matched; defaulted to Other"
    return best_cat, reason
