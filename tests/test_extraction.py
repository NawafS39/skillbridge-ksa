from skillbridge.extraction import KeywordSkillExtractor, SkillMatch
from skillbridge.taxonomy import build_alias_index, load_aliases, load_taxonomy


def _extractor() -> KeywordSkillExtractor:
    taxonomy = load_taxonomy()
    aliases = load_aliases(taxonomy=taxonomy)
    index = build_alias_index(taxonomy, aliases)
    return KeywordSkillExtractor(index)


def test_extract_arabic_alias_with_al_prefix():
    # alias table stores "جافا" (no leading ال) mapped to java; the extractor
    # must still match it when the job text attaches the definite article.
    extractor = _extractor()
    matches = extractor.extract("نستخدم الجافا في هذا المشروع", "ar")
    skill_ids = {m.skill_id for m in matches}
    assert "java" in skill_ids


def test_extract_english_boundary_java_not_inside_javascript():
    extractor = _extractor()
    matches = extractor.extract("We need a JavaScript developer with strong web skills.", "en")
    skill_ids = {m.skill_id for m in matches}
    assert "javascript" in skill_ids
    assert "java" not in skill_ids


def test_extract_java_matches_standalone():
    extractor = _extractor()
    matches = extractor.extract("We need a Java backend developer.", "en")
    skill_ids = {m.skill_id for m in matches}
    assert "java" in skill_ids


def test_extract_mixed_language_text():
    extractor = _extractor()
    matches = extractor.extract("نبحث عن مطور يجيد Python و SQL للعمل معنا", "mixed")
    skill_ids = {m.skill_id for m in matches}
    assert "python" in skill_ids
    assert "sql" in skill_ids


def test_extract_prefers_longest_match_on_overlap():
    extractor = _extractor()
    matches = extractor.extract("We need someone skilled in Power BI reporting.", "en")
    skill_ids = {m.skill_id for m in matches}
    assert "power-bi" in skill_ids


def test_extract_dedupes_repeated_skill_ids():
    extractor = _extractor()
    text = "Python developer needed. Must know Python well. Python is required."
    matches = extractor.extract(text, "en")
    python_matches = [m for m in matches if m.skill_id == "python"]
    assert len(python_matches) == 1
    assert isinstance(python_matches[0], SkillMatch)


def test_extract_returns_empty_for_irrelevant_text():
    extractor = _extractor()
    matches = extractor.extract("The weather today is sunny and warm.", "en")
    assert matches == []
