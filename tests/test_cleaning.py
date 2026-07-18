import pandas as pd

from skillbridge.cleaning import (
    dedupe_jobs,
    detect_language,
    normalize_arabic,
    normalize_city,
    normalize_text,
    normalize_title,
    parse_experience,
)


def test_normalize_arabic_strips_tashkeel_and_tatweel():
    assert normalize_arabic("مُبَرْمِج") == "مبرمج"
    assert normalize_arabic("بـــرمجة") == "برمجة"


def test_normalize_arabic_folds_alef_variants():
    assert normalize_arabic("أ") == "ا"
    assert normalize_arabic("إ") == "ا"
    assert normalize_arabic("آ") == "ا"
    assert normalize_arabic("ٱ") == "ا"
    assert normalize_arabic("مستشفى") == "مستشفي"


def test_normalize_arabic_taa_marbuta_only_for_matching():
    assert normalize_arabic("مدرسة") == "مدرسة"
    assert normalize_arabic("مدرسة", for_matching=True) == "مدرسه"


def test_normalize_arabic_keeps_hamza_variants():
    assert normalize_arabic("مسؤول") == "مسؤول"
    assert normalize_arabic("سئل") == "سئل"


def test_normalize_text_lowercases_latin_and_collapses_whitespace():
    assert normalize_text("  Data   Analyst  ") == "data analyst"


def test_normalize_text_strips_zero_width_chars():
    assert normalize_text("بايثون​مطور") == "بايثونمطور"


def test_normalize_city_maps_variants():
    assert normalize_city("الرياض") == "Riyadh"
    assert normalize_city("Riyadh") == "Riyadh"
    assert normalize_city("riyadh") == "Riyadh"
    assert normalize_city("جدة") == "Jeddah"
    assert normalize_city("Jedda") == "Jeddah"
    assert normalize_city("الدمام") == "Dammam"
    assert normalize_city("مكة") == "Makkah"
    assert normalize_city("المدينة المنورة") == "Madinah"
    assert normalize_city("الخبر") == "Khobar"
    assert normalize_city("تبوك") == "Tabuk"
    assert normalize_city("أبها") == "Abha"
    assert normalize_city("بريدة") == "Buraydah"
    assert normalize_city("عن بعد") == "Remote"
    assert normalize_city("Remote") == "Remote"


def test_normalize_city_unknown_returns_other():
    assert normalize_city("Atlantis") == "Other"
    assert normalize_city("") == "Other"


def test_normalize_title_strips_noise():
    assert normalize_title("مطلوب محلل بيانات") == normalize_text("محلل بيانات")
    assert normalize_title("محلل بيانات - عاجل") == normalize_text("محلل بيانات")
    assert normalize_title("Data Analyst (Urgent)") == normalize_text("Data Analyst")
    assert normalize_title("Data Analyst | Riyadh") == normalize_text("Data Analyst")


def test_parse_experience_buckets():
    assert parse_experience("خريج جديد") == "fresh"
    assert parse_experience("حديث التخرج") == "fresh"
    assert parse_experience("fresh graduate") == "fresh"
    assert parse_experience("entry level") == "fresh"
    assert parse_experience("0-2 years") == "fresh"
    assert parse_experience("1-3 سنوات") == "junior"
    assert parse_experience("3-5 years") == "mid"
    assert parse_experience("خبرة 5 سنوات") == "senior"
    assert parse_experience("senior") == "senior"
    assert parse_experience("+7 years") == "senior"
    assert parse_experience("قائد فريق") == "lead"
    assert parse_experience("lead") == "lead"
    assert parse_experience("غير محدد") == "unspecified"
    assert parse_experience("") == "unspecified"
    assert parse_experience(None) == "unspecified"


def test_detect_language():
    assert detect_language("مطور برمجيات يعمل في الرياض ويجيد العمل ضمن فريق") == "ar"
    assert detect_language("Software developer with strong communication skills") == "en"
    assert detect_language("نستخدم Python و SQL و Docker و Git بشكل يومي في هذا المشروع الكبير") == "mixed"


def test_dedupe_jobs_removes_exact_duplicates():
    df = pd.DataFrame([
        {"title": "Data Analyst", "company": "Acme", "description": "Analyze data using SQL and Excel."},
        {"title": "Data Analyst", "company": "Acme", "description": "Analyze data using SQL and Excel."},
        {"title": "Software Engineer", "company": "Acme", "description": "Build backend services."},
    ])
    deduped, n_removed = dedupe_jobs(df)
    assert n_removed == 1
    assert len(deduped) == 2


def test_dedupe_jobs_removes_near_duplicates_with_diacritics_and_whitespace():
    df = pd.DataFrame([
        {"title": "محلل بيانات", "company": "شركة الرياض", "description": "نبحث عن محلل بيانات يجيد استخدام إكسل و SQL"},
        {"title": "مُحَلِّل  بيانات", "company": "شركة الرياض", "description": "نبحث عن محلل بيانات يجيد استخدام إكسل و SQL"},
    ])
    deduped, n_removed = dedupe_jobs(df)
    assert n_removed == 1
    assert len(deduped) == 1


def test_dedupe_jobs_keeps_distinct_rows():
    df = pd.DataFrame([
        {"title": "Data Analyst", "company": "Acme", "description": "Analyze data."},
        {"title": "Data Analyst", "company": "Beta", "description": "Analyze data."},
    ])
    deduped, n_removed = dedupe_jobs(df)
    assert n_removed == 0
    assert len(deduped) == 2
