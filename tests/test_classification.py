from skillbridge.classification import classify_job
from skillbridge.cleaning import normalize_title
from skillbridge.taxonomy import load_taxonomy


def _taxonomy():
    return load_taxonomy()


def test_classify_data_and_analytics():
    taxonomy = _taxonomy()
    title_norm = normalize_title("محلل بيانات")
    category, reason = classify_job(title_norm, ["sql", "power-bi"], taxonomy)
    assert category == "Data and Analytics"
    assert reason


def test_classify_software_development():
    taxonomy = _taxonomy()
    title_norm = normalize_title("Software Developer")
    category, reason = classify_job(title_norm, ["python", "git"], taxonomy)
    assert category == "Software Development"


def test_classify_cybersecurity():
    taxonomy = _taxonomy()
    title_norm = normalize_title("مهندس أمن سيبراني")
    category, reason = classify_job(title_norm, ["cybersecurity", "penetration-testing"], taxonomy)
    assert category == "Cybersecurity"


def test_classify_cloud_and_devops():
    taxonomy = _taxonomy()
    title_norm = normalize_title("DevOps Engineer")
    category, reason = classify_job(title_norm, ["aws", "kubernetes"], taxonomy)
    assert category == "Cloud and DevOps"


def test_classify_networking():
    taxonomy = _taxonomy()
    title_norm = normalize_title("مهندس شبكات")
    category, reason = classify_job(title_norm, ["cisco", "tcp-ip"], taxonomy)
    assert category == "Networking"


def test_classify_it_support():
    taxonomy = _taxonomy()
    title_norm = normalize_title("IT Support Specialist")
    category, reason = classify_job(title_norm, ["help-desk", "technical-support"], taxonomy)
    assert category == "IT Support"


def test_classify_other_via_business_skills():
    taxonomy = _taxonomy()
    title_norm = normalize_title("مدير مشاريع")
    category, reason = classify_job(title_norm, ["project-management", "sap"], taxonomy)
    assert category == "Other"


def test_classify_other_fallback_when_no_signals():
    taxonomy = _taxonomy()
    title_norm = normalize_title("Untitled Role")
    category, reason = classify_job(title_norm, [], taxonomy)
    assert category == "Other"
    assert "no signals" in reason.lower() or reason


def test_classify_databases_split_weight_favors_data_over_softdev():
    taxonomy = _taxonomy()
    title_norm = normalize_title("Untitled Role")
    category, reason = classify_job(title_norm, ["sql"], taxonomy)
    assert category == "Data and Analytics"
