"""Local cleaning/normalization rules for SkillBridge KSA.

All rules here are OUR reimplementation (rules adapted from common Arabic NLP
practice, CAMeL-style, reimplemented — no external dependency such as
camel-tools is used).
"""
from __future__ import annotations

import hashlib
import re

import pandas as pd

_TASHKEEL_RE = re.compile(r"[ً-ْ]")
_TATWEEL_RE = re.compile(r"ـ")
_ZERO_WIDTH_RE = re.compile(r"[​-‏﻿]")
_ALEF_RE = re.compile(r"[أإآٱ]")  # أ إ آ ٱ -> ا
_WHITESPACE_RE = re.compile(r"\s+")


def normalize_arabic(text: str, for_matching: bool = False) -> str:
    """Normalize Arabic script text.

    Removes tashkeel (U+064B-U+0652) and tatweel (U+0640); normalizes
    alef variants (أ إ آ ٱ -> ا) and ى -> ي; collapses whitespace.
    Keeps ؤ/ئ as-is (not folded to و).

    When ``for_matching`` is True, additionally folds ة -> ه — a
    matching-only rule that must never be applied to display text.
    """
    if text is None:
        return ""
    t = _TASHKEEL_RE.sub("", text)
    t = _TATWEEL_RE.sub("", t)
    t = _ALEF_RE.sub("ا", t)
    t = t.replace("ى", "ي")
    if for_matching:
        t = t.replace("ة", "ه")
    t = _WHITESPACE_RE.sub(" ", t).strip()
    return t


def normalize_text(text: str, lang_hint: str | None = None, for_matching: bool = False) -> str:
    """Strip, collapse whitespace, lowercase Latin, apply normalize_arabic,
    and remove zero-width characters.

    ``for_matching`` is forwarded to :func:`normalize_arabic` (extra keyword
    not present on the original signature sketch in the plan, added because
    ``dedupe_jobs``/``build_alias_index`` explicitly require the matching
    variant of Arabic normalization — see plan §3/§4).
    """
    if text is None:
        return ""
    t = str(text).strip()
    t = _ZERO_WIDTH_RE.sub("", t)
    t = t.lower()
    t = normalize_arabic(t, for_matching=for_matching)
    t = _WHITESPACE_RE.sub(" ", t).strip()
    return t


_CITY_RAW_PAIRS: list[tuple[str, str]] = [
    ("الرياض", "Riyadh"), ("Riyadh", "Riyadh"), ("riyadh", "Riyadh"),
    ("جدة", "Jeddah"), ("Jeddah", "Jeddah"), ("Jedda", "Jeddah"),
    ("الدمام", "Dammam"), ("Dammam", "Dammam"),
    ("مكة", "Makkah"), ("Makkah", "Makkah"),
    ("المدينة المنورة", "Madinah"), ("Madinah", "Madinah"),
    ("الخبر", "Khobar"), ("Khobar", "Khobar"),
    ("تبوك", "Tabuk"), ("Tabuk", "Tabuk"),
    ("أبها", "Abha"), ("Abha", "Abha"),
    ("بريدة", "Buraydah"), ("Buraydah", "Buraydah"),
    ("عن بعد", "Remote"), ("Remote", "Remote"),
]

_CITY_INDEX: dict[str, str] = {
    normalize_text(raw, for_matching=True): canonical for raw, canonical in _CITY_RAW_PAIRS
}


def normalize_city(raw: str) -> str:
    """Map a raw city string (any of the known AR/EN variants, any casing)
    to its canonical English form. Unknown values map to ``"Other"``."""
    if not raw:
        return "Other"
    key = normalize_text(raw, for_matching=True)
    return _CITY_INDEX.get(key, "Other")


_TRAILING_PIPE_RE = re.compile(r"\s*\|\s*[^|]+$")
_URGENT_PAREN_RE = re.compile(r"\(\s*(urgent|عاجل)\s*\)", re.IGNORECASE)
_URGENT_SUFFIX_RE = re.compile(r"\s*[-–]\s*(urgent|عاجل)\s*$", re.IGNORECASE)
_URGENT_TOKEN_PREFIX_RE = re.compile(r"^\s*(urgent)\s+", re.IGNORECASE)
_URGENT_TOKEN_SUFFIX_RE = re.compile(r"\s+(urgent|عاجل)\s*$", re.IGNORECASE)
_MATLOOB_PREFIX_RE = re.compile(r"^\s*مطلوب\s+")


def normalize_title(raw: str) -> str:
    """Strip scraping noise (prefixes/suffixes/parentheticals/trailing city
    tag) from a raw job title, then apply :func:`normalize_text`."""
    if raw is None:
        return ""
    t = str(raw).strip()
    t = _TRAILING_PIPE_RE.sub("", t)
    t = _URGENT_PAREN_RE.sub("", t)
    t = _URGENT_SUFFIX_RE.sub("", t)
    t = _MATLOOB_PREFIX_RE.sub("", t)
    t = _URGENT_TOKEN_PREFIX_RE.sub("", t)
    t = _URGENT_TOKEN_SUFFIX_RE.sub("", t)
    t = t.strip()
    return normalize_text(t)


_LEAD_RE = re.compile(r"(lead|قائد|مدير فريق)", re.IGNORECASE)
_SENIOR_RE = re.compile(r"(5\+|senior|خبير|5 سنوات|\+7|7\+)", re.IGNORECASE)
_MID_RE = re.compile(r"(3-5|mid|4 سنوات)", re.IGNORECASE)
_JUNIOR_RE = re.compile(r"(1-3|junior|مبتدئ)", re.IGNORECASE)
_FRESH_RE = re.compile(r"(خريج|حديث التخرج|fresh|entry|0-2|0-1)", re.IGNORECASE)


def parse_experience(raw: str) -> str:
    """Classify a raw experience string into one of
    fresh|junior|mid|senior|lead|unspecified using AR+EN regex rules."""
    if raw is None or not str(raw).strip():
        return "unspecified"
    t = normalize_text(raw)
    if _LEAD_RE.search(t):
        return "lead"
    if _SENIOR_RE.search(t):
        return "senior"
    if _MID_RE.search(t):
        return "mid"
    if _JUNIOR_RE.search(t):
        return "junior"
    if _FRESH_RE.search(t):
        return "fresh"
    return "unspecified"


_ARABIC_CHAR_RE = re.compile(r"[؀-ۿ]")
_LATIN_CHAR_RE = re.compile(r"[A-Za-z]")


def detect_language(text: str) -> str:
    """Return "ar" if >70% of letters are Arabic-script, "en" if >70% are
    Latin, else "mixed"."""
    if not text:
        return "mixed"
    arabic_count = len(_ARABIC_CHAR_RE.findall(text))
    latin_count = len(_LATIN_CHAR_RE.findall(text))
    total = arabic_count + latin_count
    if total == 0:
        return "mixed"
    if arabic_count / total > 0.7:
        return "ar"
    if latin_count / total > 0.7:
        return "en"
    return "mixed"


def dedupe_jobs(df: pd.DataFrame) -> tuple[pd.DataFrame, int]:
    """Drop rows whose fingerprint
    sha1(normalize_text(title, for_matching=True) + company.lower() +
    normalize_text(description)[:200]) repeats. Returns (deduped_df,
    n_removed)."""
    seen: set[str] = set()
    keep_mask = []
    for _, row in df.iterrows():
        title_key = normalize_text(row.get("title", ""), for_matching=True)
        company_key = str(row.get("company", "")).strip().lower()
        desc_key = normalize_text(row.get("description", ""))[:200]
        fingerprint = hashlib.sha1(
            (title_key + company_key + desc_key).encode("utf-8")
        ).hexdigest()
        if fingerprint in seen:
            keep_mask.append(False)
        else:
            seen.add(fingerprint)
            keep_mask.append(True)
    mask_series = pd.Series(keep_mask, index=df.index)
    deduped = df[mask_series].reset_index(drop=True)
    n_removed = len(df) - len(deduped)
    return deduped, n_removed
