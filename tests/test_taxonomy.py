import csv

import pytest

from skillbridge.config import SAMPLE_DIR
from skillbridge.taxonomy import Alias, Skill, build_alias_index, load_aliases, load_taxonomy


def test_load_taxonomy_reads_sample_csv():
    taxonomy = load_taxonomy()
    assert len(taxonomy) >= 60
    assert "python" in taxonomy
    assert taxonomy["python"].esco_group == "programming languages"
    assert taxonomy["python"].label_ar
    for skill in taxonomy.values():
        assert isinstance(skill, Skill)


def test_load_aliases_reads_sample_csv():
    aliases = load_aliases()
    assert len(aliases) >= 40
    assert all(isinstance(a, Alias) for a in aliases)
    assert any(a.alias == "بايثون" and a.skill_id == "python" for a in aliases)


def test_load_aliases_validates_against_taxonomy_ok():
    taxonomy = load_taxonomy()
    aliases = load_aliases(taxonomy=taxonomy)
    assert len(aliases) >= 40


def test_load_aliases_unknown_skill_id_raises_value_error(tmp_path):
    taxonomy = load_taxonomy()
    bad_path = tmp_path / "aliases_bad.csv"
    with open(bad_path, "w", encoding="utf-8", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(["alias", "lang", "skill_id", "note"])
        writer.writerow(["فوتران", "ar", "fortran-not-in-taxonomy", ""])

    with pytest.raises(ValueError, match="fortran-not-in-taxonomy"):
        load_aliases(bad_path, taxonomy=taxonomy)


def test_build_alias_index_includes_aliases_labels_and_skill_ids():
    taxonomy = load_taxonomy()
    aliases = load_aliases(taxonomy=taxonomy)
    index = build_alias_index(taxonomy, aliases)

    # alias surface form present
    assert index.get("بايثون") == "python"
    # esco_label normalized
    assert index.get("python") == "python"
    # label_ar normalized
    assert index.get("جافا سكريبت") == "javascript"
    # skill_id with '-' -> ' '
    assert index.get("machine learning") == "machine-learning"
