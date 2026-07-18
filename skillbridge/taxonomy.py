"""ESCO-subset skill taxonomy + Saudi bilingual alias table loading."""
from __future__ import annotations

import csv
from dataclasses import dataclass
from pathlib import Path

from .cleaning import normalize_text
from .config import SAMPLE_DIR

DEFAULT_TAXONOMY_PATH = SAMPLE_DIR / "esco_skills_subset.csv"
DEFAULT_ALIASES_PATH = SAMPLE_DIR / "aliases_sa.csv"


@dataclass(frozen=True)
class Skill:
    skill_id: str
    esco_label: str
    esco_group: str
    label_ar: str


@dataclass(frozen=True)
class Alias:
    alias: str
    lang: str
    skill_id: str


def load_taxonomy(path: Path = DEFAULT_TAXONOMY_PATH) -> dict[str, Skill]:
    """Load the ESCO skills subset CSV into a dict keyed by skill_id."""
    taxonomy: dict[str, Skill] = {}
    with open(path, encoding="utf-8", newline="") as f:
        reader = csv.DictReader(f)
        for row in reader:
            skill_id = row["skill_id"].strip()
            taxonomy[skill_id] = Skill(
                skill_id=skill_id,
                esco_label=row["esco_label"].strip(),
                esco_group=row["esco_group"].strip(),
                label_ar=row["label_ar"].strip(),
            )
    return taxonomy


def load_aliases(
    path: Path = DEFAULT_ALIASES_PATH,
    taxonomy: dict[str, Skill] | None = None,
) -> list[Alias]:
    """Load the Saudi bilingual alias table CSV.

    If ``taxonomy`` is provided, every alias's skill_id is validated against
    it; unknown skill_ids raise ``ValueError`` listing all of them.
    """
    aliases: list[Alias] = []
    with open(path, encoding="utf-8", newline="") as f:
        reader = csv.DictReader(f)
        for row in reader:
            aliases.append(
                Alias(
                    alias=row["alias"].strip(),
                    lang=row["lang"].strip(),
                    skill_id=row["skill_id"].strip(),
                )
            )
    if taxonomy is not None:
        unknown = sorted({a.skill_id for a in aliases if a.skill_id not in taxonomy})
        if unknown:
            raise ValueError(
                f"Unknown skill_id(s) referenced in aliases file: {', '.join(unknown)}"
            )
    return aliases


def build_alias_index(taxonomy: dict[str, Skill], aliases: list[Alias]) -> dict[str, str]:
    """Build a normalized-surface-form -> skill_id index.

    Includes every alias, every esco_label (lowercased/normalized), every
    label_ar (normalized), and each skill_id with '-' replaced by ' '.
    """
    index: dict[str, str] = {}
    for alias in aliases:
        key = normalize_text(alias.alias, for_matching=True)
        if key:
            index[key] = alias.skill_id
    for skill_id, skill in taxonomy.items():
        label_key = normalize_text(skill.esco_label, for_matching=True)
        if label_key:
            index[label_key] = skill_id
        ar_key = normalize_text(skill.label_ar, for_matching=True)
        if ar_key:
            index[ar_key] = skill_id
        id_key = normalize_text(skill_id.replace("-", " "), for_matching=True)
        if id_key:
            index[id_key] = skill_id
    return index
