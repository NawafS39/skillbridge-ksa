"""Skill extraction from free text.

``SkillExtractor`` is a protocol/adapter seam: today only a deterministic
keyword matcher (``KeywordSkillExtractor``) implements it, but the same
interface is meant to be satisfiable by a future embedding-based extractor
(e.g. the ESCO Skill Extractor / Tabiya) without touching call sites.
"""
from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Protocol

from .cleaning import normalize_text

_ARABIC_ONLY_RE = re.compile(r"^[؀-ۿ\s]+$")


@dataclass(frozen=True)
class SkillMatch:
    skill_id: str
    surface: str
    start: int
    end: int


class SkillExtractor(Protocol):
    """Adapter seam: any object implementing ``extract`` can be swapped in,
    including a future embedding-based extractor (ESCO Skill Extractor /
    Tabiya) — deterministic keyword matching is only today's implementation.
    """

    def extract(self, text: str, lang: str) -> list[SkillMatch]:
        ...


def _compile_pattern(surface: str) -> re.Pattern[str]:
    if _ARABIC_ONLY_RE.fullmatch(surface):
        body = r"(?:ال)?" + re.escape(surface)
        return re.compile(r"(?<!\w)" + body + r"(?!\w)", re.UNICODE)
    return re.compile(
        r"(?<![A-Za-z0-9])" + re.escape(surface) + r"(?![A-Za-z0-9])",
        re.IGNORECASE,
    )


class KeywordSkillExtractor:
    """Deterministic keyword-based skill extractor.

    Builds one boundary-aware regex per surface form in the alias index.
    Latin surfaces use ``(?<![A-Za-z0-9])surface(?![A-Za-z0-9])``
    (case-insensitive) so e.g. "java" never matches inside "javascript".
    Arabic surfaces allow an optional leading "ال" and match against the
    ``for_matching``-normalized text, with matches reported as offsets into
    that normalized text (acceptable per spec — no offset map back to the
    original text is maintained).

    Longest surface forms are tried first; once a span is covered by a
    match it cannot be matched again by a shorter, overlapping surface.
    Repeated skill_ids within one document are deduped, keeping the first
    surface+offset found as evidence.
    """

    def __init__(self, alias_index: dict[str, str]) -> None:
        surfaces = sorted(
            (s for s in alias_index if s), key=len, reverse=True
        )
        self._patterns: list[tuple[re.Pattern[str], str]] = [
            (_compile_pattern(s), alias_index[s]) for s in surfaces
        ]

    def extract(self, text: str, lang: str) -> list[SkillMatch]:
        norm = normalize_text(text, for_matching=True)
        covered = bytearray(len(norm))
        matches: list[SkillMatch] = []
        seen_skill_ids: set[str] = set()
        for pattern, skill_id in self._patterns:
            for m in pattern.finditer(norm):
                start, end = m.start(), m.end()
                if end > start and any(covered[start:end]):
                    continue
                for i in range(start, end):
                    covered[i] = 1
                if skill_id not in seen_skill_ids:
                    matches.append(SkillMatch(skill_id=skill_id, surface=m.group(0), start=start, end=end))
                    seen_skill_ids.add(skill_id)
        return matches
