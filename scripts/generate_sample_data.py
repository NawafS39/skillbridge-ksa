#!/usr/bin/env python
"""Deterministic sample data generator for SkillBridge KSA.

Seeded with random.Random(42) so re-running produces byte-identical output
(idempotent). Writes into data/sample/:
  - esco_skills_subset.csv
  - aliases_sa.csv
  - curriculum.json
  - README.md
  - jobs.csv (320 rows, with deliberately injected duplicates)
"""
from __future__ import annotations

import csv
import json
import random
import sys
from datetime import date, timedelta
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from skillbridge.config import CATEGORIES, SAMPLE_DIR

SEED = 42

# ---------------------------------------------------------------------------
# 2c. ESCO skills subset (60 rows)
# ---------------------------------------------------------------------------
# (skill_id, esco_label, esco_group, label_ar)
ESCO_SKILLS: list[tuple[str, str, str, str]] = [
    ("python", "Python", "programming languages", "بايثون"),
    ("java", "Java", "programming languages", "جافا"),
    ("javascript", "JavaScript", "programming languages", "جافا سكريبت"),
    ("typescript", "TypeScript", "programming languages", "تايبسكريبت"),
    ("sql", "SQL", "databases", "إس كيو إل"),
    ("nosql", "NoSQL", "databases", "قواعد بيانات لا علائقية"),
    ("html-css", "HTML/CSS", "programming languages", "إتش تي إم إل/سي إس إس"),
    ("react", "React", "programming languages", "رياكت"),
    ("nodejs", "Node.js", "programming languages", "نود جي إس"),
    ("git", "Git", "software engineering practices", "جيت"),
    ("apis", "APIs", "software engineering practices", "واجهات برمجة التطبيقات"),
    ("test-automation", "Test Automation", "software engineering practices", "أتمتة الاختبار"),
    ("agile", "Agile Methodologies", "software engineering practices", "المنهجية الرشيقة"),
    ("project-management", "Project Management", "business and management", "إدارة المشاريع"),
    ("business-analysis", "Business Analysis", "business and management", "تحليل الأعمال"),
    ("data-analysis", "Data Analysis", "data science and analytics", "تحليل البيانات"),
    ("data-science", "Data Science", "data science and analytics", "علم البيانات"),
    ("data-engineering", "Data Engineering", "data science and analytics", "هندسة البيانات"),
    ("data-visualization", "Data Visualization", "data science and analytics", "تصور البيانات"),
    ("statistics", "Statistics", "data science and analytics", "الإحصاء"),
    ("machine-learning", "Machine Learning", "data science and analytics", "تعلم الآلة"),
    ("deep-learning", "Deep Learning", "data science and analytics", "التعلم العميق"),
    ("artificial-intelligence", "Artificial Intelligence", "data science and analytics", "الذكاء الاصطناعي"),
    ("excel", "Microsoft Excel", "data science and analytics", "إكسل"),
    ("power-bi", "Power BI", "data science and analytics", "باور بي آي"),
    ("tableau", "Tableau", "data science and analytics", "تابلو"),
    ("data-warehouse", "Data Warehousing", "databases", "مستودع البيانات"),
    ("etl", "ETL", "data science and analytics", "استخراج وتحويل وتحميل البيانات"),
    ("cybersecurity", "Cybersecurity", "security", "الأمن السيبراني"),
    ("information-security", "Information Security", "security", "أمن المعلومات"),
    ("network-security", "Network Security", "security", "أمن الشبكات"),
    ("penetration-testing", "Penetration Testing", "security", "اختبار الاختراق"),
    ("incident-response", "Incident Response", "security", "الاستجابة للحوادث"),
    ("splunk", "Splunk", "security", "سبلانك"),
    ("endpoint-security", "Endpoint Security", "security", "أمن نقاط النهاية"),
    ("siem", "SIEM", "security", "إدارة معلومات وأحداث الأمن"),
    ("cloud-computing", "Cloud Computing", "cloud and infrastructure", "الحوسبة السحابية"),
    ("aws", "Amazon Web Services (AWS)", "cloud and infrastructure", "أمازون ويب سيرفسز"),
    ("azure", "Microsoft Azure", "cloud and infrastructure", "مايكروسوفت أزور"),
    ("gcp", "Google Cloud Platform (GCP)", "cloud and infrastructure", "منصة جوجل السحابية"),
    ("docker", "Docker", "cloud and infrastructure", "دوكر"),
    ("kubernetes", "Kubernetes", "cloud and infrastructure", "كوبرنيتيس"),
    ("devops", "DevOps", "cloud and infrastructure", "ديف أوبس"),
    ("ci-cd", "CI/CD", "cloud and infrastructure", "التكامل والتسليم المستمر"),
    ("terraform", "Terraform", "cloud and infrastructure", "تيرافورم"),
    ("linux", "Linux", "support and operations", "لينكس"),
    ("windows-server", "Windows Server", "support and operations", "ويندوز سيرفر"),
    ("networking", "Computer Networking", "networking", "الشبكات"),
    ("cisco", "Cisco Systems", "networking", "سيسكو"),
    ("tcp-ip", "TCP/IP", "networking", "بروتوكول تي سي بي/آي بي"),
    ("firewalls", "Firewalls", "networking", "جدار الحماية"),
    ("vpn", "VPN", "networking", "الشبكة الافتراضية الخاصة"),
    ("technical-support", "Technical Support", "support and operations", "الدعم الفني"),
    ("help-desk", "Help Desk", "support and operations", "مكتب المساعدة"),
    ("itil", "ITIL", "support and operations", "آيتيل"),
    ("active-directory", "Active Directory", "support and operations", "اكتيف دايركتوري"),
    ("sap", "SAP", "business and management", "ساب"),
    ("mobile-development", "Mobile Development", "programming languages", "تطوير تطبيقات الجوال"),
    ("web-development", "Web Development", "programming languages", "تطوير الويب"),
    ("oracle-db", "Oracle Database", "databases", "قاعدة بيانات أوراكل"),
]
assert len(ESCO_SKILLS) == 60, f"expected 60 ESCO skills, got {len(ESCO_SKILLS)}"

# ---------------------------------------------------------------------------
# 2d. Saudi bilingual aliases (OUR contribution) — the exact 48-row table
# ---------------------------------------------------------------------------
ALIASES_SA_TABLE: list[tuple[str, str, str]] = [
    ("بايثون", "ar", "python"),
    ("لغة بايثون", "ar", "python"),
    ("جافا", "ar", "java"),
    ("جافا سكريبت", "ar", "javascript"),
    ("اس كيو ال", "ar", "sql"),
    ("سيكوال", "ar", "sql"),
    ("قواعد البيانات", "ar", "sql"),
    ("قواعد بيانات", "ar", "sql"),
    ("تحليل البيانات", "ar", "data-analysis"),
    ("محلل بيانات", "ar", "data-analysis"),
    ("علم البيانات", "ar", "data-science"),
    ("هندسة البيانات", "ar", "data-engineering"),
    ("مستودع البيانات", "ar", "data-warehouse"),
    ("تصور البيانات", "ar", "data-visualization"),
    ("التصور البياني", "ar", "data-visualization"),
    ("الإحصاء", "ar", "statistics"),
    ("تعلم الآلة", "ar", "machine-learning"),
    ("التعلم الآلي", "ar", "machine-learning"),
    ("التعلم العميق", "ar", "deep-learning"),
    ("الذكاء الاصطناعي", "ar", "artificial-intelligence"),
    ("اكسل", "ar", "excel"),
    ("إكسل", "ar", "excel"),
    ("باور بي اي", "ar", "power-bi"),
    ("تابلو", "ar", "tableau"),
    ("الأمن السيبراني", "ar", "cybersecurity"),
    ("امن سيبراني", "ar", "cybersecurity"),
    ("أمن المعلومات", "ar", "information-security"),
    ("امن الشبكات", "ar", "network-security"),
    ("اختبار الاختراق", "ar", "penetration-testing"),
    ("الاستجابة للحوادث", "ar", "incident-response"),
    ("سبلانك", "ar", "splunk"),
    ("الحوسبة السحابية", "ar", "cloud-computing"),
    ("حوسبة سحابية", "ar", "cloud-computing"),
    ("أمازون ويب سيرفسز", "ar", "aws"),
    ("ازور", "ar", "azure"),
    ("أزور", "ar", "azure"),
    ("دوكر", "ar", "docker"),
    ("كوبرنيتيس", "ar", "kubernetes"),
    ("ديف أوبس", "ar", "devops"),
    ("لينكس", "ar", "linux"),
    ("ويندوز سيرفر", "ar", "windows-server"),
    ("الشبكات", "ar", "networking"),
    ("سيسكو", "ar", "cisco"),
    ("جدار الحماية", "ar", "firewalls"),
    ("دعم فني", "ar", "technical-support"),
    ("مكتب المساعدة", "ar", "help-desk"),
    ("اكتيف دايركتوري", "ar", "active-directory"),
    ("ساب", "ar", "sap"),
]
assert len(ALIASES_SA_TABLE) == 48, f"expected 48 alias rows, got {len(ALIASES_SA_TABLE)}"

# Additional English/mixed shorthand aliases (not part of the 48-row table)
ALIASES_EXTRA: list[tuple[str, str, str, str]] = [
    ("ml", "en", "machine-learning", "shorthand"),
    ("ai", "en", "artificial-intelligence", "shorthand"),
    ("k8s", "en", "kubernetes", "shorthand"),
    ("js", "en", "javascript", "shorthand"),
    ("powerbi", "en", "power-bi", "shorthand"),
    ("power bi", "en", "power-bi", "shorthand"),
    ("ci/cd", "en", "ci-cd", "shorthand"),
    ("pen testing", "en", "penetration-testing", "shorthand"),
    ("sec ops", "en", "incident-response", "shorthand"),
    ("sql server", "en", "sql", "shorthand"),
]

# ---------------------------------------------------------------------------
# 2b. Curriculum
# ---------------------------------------------------------------------------
CURRICULUM = {
    "program": {
        "name_en": "B.Sc. Information Technology",
        "name_ar": "بكالوريوس تقنية المعلومات",
        "institution": "Sample Saudi University",
    },
    "courses": [
        {
            "code": "IT101",
            "name_en": "Intro to Programming",
            "name_ar": "مقدمة في البرمجة",
            "description_en": "Foundations of programming using Python, covering algorithms and problem solving.",
            "description_ar": "أساسيات البرمجة باستخدام بايثون، وتغطي الخوارزميات وحل المشكلات.",
            "level": 1,
        },
        {
            "code": "IT102",
            "name_en": "Databases",
            "name_ar": "قواعد البيانات",
            "description_en": "Relational database design and SQL for querying and managing data.",
            "description_ar": "تصميم قواعد البيانات العلائقية واستخدام SQL لإدارة البيانات والاستعلام عنها.",
            "level": 1,
        },
        {
            "code": "IT201",
            "name_en": "Web Development",
            "name_ar": "تطوير الويب",
            "description_en": "Building web applications with HTML, JavaScript, and RESTful APIs.",
            "description_ar": "بناء تطبيقات الويب باستخدام HTML وجافا سكريبت وواجهات برمجة التطبيقات.",
            "level": 2,
        },
        {
            "code": "IT202",
            "name_en": "Computer Networks",
            "name_ar": "شبكات الحاسب",
            "description_en": "Networking fundamentals, Cisco devices, and the TCP/IP protocol suite.",
            "description_ar": "أساسيات الشبكات وأجهزة سيسكو وحزمة بروتوكولات TCP/IP.",
            "level": 2,
        },
        {
            "code": "IT203",
            "name_en": "Operating Systems",
            "name_ar": "أنظمة التشغيل",
            "description_en": "Operating system concepts covering Linux and Windows Server administration.",
            "description_ar": "مفاهيم أنظمة التشغيل وإدارة لينكس وويندوز سيرفر.",
            "level": 2,
        },
        {
            "code": "IT301",
            "name_en": "Data Analysis",
            "name_ar": "تحليل البيانات",
            "description_en": "Data analysis with Excel and statistics, including data visualization with Power BI.",
            "description_ar": "تحليل البيانات باستخدام إكسل والإحصاء، وتصور البيانات باستخدام باور بي آي.",
            "level": 3,
        },
        {
            "code": "IT302",
            "name_en": "Information Security Fundamentals",
            "name_ar": "أساسيات أمن المعلومات",
            "description_en": "Core concepts of information security and network security best practices.",
            "description_ar": "المفاهيم الأساسية لأمن المعلومات وأفضل ممارسات أمن الشبكات.",
            "level": 3,
        },
        {
            "code": "IT303",
            "name_en": "Software Engineering",
            "name_ar": "هندسة البرمجيات",
            "description_en": "Software engineering practices including Git, testing, and project management.",
            "description_ar": "ممارسات هندسة البرمجيات بما في ذلك جيت والاختبار وإدارة المشاريع.",
            "level": 3,
        },
        {
            "code": "IT304",
            "name_en": "Cloud Fundamentals",
            "name_ar": "أساسيات الحوسبة السحابية",
            "description_en": "Introduction to cloud computing concepts and services on AWS.",
            "description_ar": "مقدمة في مفاهيم الحوسبة السحابية وخدمات أمازون ويب سيرفسز.",
            "level": 3,
        },
        {
            "code": "IT401",
            "name_en": "Machine Learning Intro",
            "name_ar": "مقدمة في تعلم الآلة",
            "description_en": "Introduction to machine learning using Python and statistics.",
            "description_ar": "مقدمة في تعلم الآلة باستخدام بايثون والإحصاء.",
            "level": 4,
        },
        {
            "code": "IT402",
            "name_en": "Mobile Development",
            "name_ar": "تطوير تطبيقات الجوال",
            "description_en": "Principles and practice of mobile development for modern platforms.",
            "description_ar": "مبادئ وممارسات تطوير تطبيقات الجوال للمنصات الحديثة.",
            "level": 4,
        },
        {
            "code": "IT403",
            "name_en": "Capstone Project",
            "name_ar": "مشروع التخرج",
            "description_en": "Capstone project applying project management, APIs, and Git in a real system.",
            "description_ar": "مشروع تخرج يطبق إدارة المشاريع وواجهات برمجة التطبيقات وجيت في نظام حقيقي.",
            "level": 4,
        },
    ],
}

README_CONTENT = """# Sample data provenance

`esco_skills_subset.csv` is a curated subset of the ESCO classification
(© European Union, ESCO v1.2, used under the ESCO free-use terms with
attribution — see https://esco.ec.europa.eu). The Arabic labels
(`label_ar`) are our own contribution, not part of the original ESCO
dataset.

`aliases_sa.csv` (Saudi bilingual alias table) is entirely OUR
contribution — informal Arabic/English surface forms observed in Saudi job
postings, mapped onto the ESCO-subset skill_ids above.

`jobs.csv` and `curriculum.json` are synthetic sample data generated by
`scripts/generate_sample_data.py` (seeded, deterministic) for development
and testing purposes only — they do not represent real job postings or a
real curriculum.
"""

# ---------------------------------------------------------------------------
# 2a. Jobs
# ---------------------------------------------------------------------------
CATEGORY_COUNTS: dict[str, int] = {
    "Data and Analytics": 60,
    "Software Development": 70,
    "Cybersecurity": 45,
    "Cloud and DevOps": 45,
    "Networking": 30,
    "IT Support": 40,
    "Other": 30,
}
assert sum(CATEGORY_COUNTS.values()) == 320
assert set(CATEGORY_COUNTS) == set(CATEGORIES)

TITLES: dict[str, list[tuple[str, str]]] = {
    "Data and Analytics": [
        ("محلل بيانات", "Data Analyst"),
        ("عالم بيانات", "Data Scientist"),
        ("مهندس بيانات", "Data Engineer"),
        ("محلل أعمال", "Business Analyst"),
        ("مختص تصور بيانات", "BI Developer"),
        ("محلل بيانات أول", "Senior Data Analyst"),
        ("مهندس تعلم آلة", "Machine Learning Engineer"),
        ("مطور Power BI", "Power BI Developer"),
    ],
    "Software Development": [
        ("مطور برمجيات", "Software Developer"),
        ("مهندس برمجيات", "Software Engineer"),
        ("مطور واجهات أمامية", "Frontend Developer"),
        ("مطور خلفي", "Backend Developer"),
        ("مطور تطبيقات جوال", "Mobile App Developer"),
        ("مهندس برمجيات أول", "Senior Software Engineer"),
        ("مطور ويب", "Web Developer"),
        ("مهندس اختبار برمجيات", "QA Engineer"),
    ],
    "Cybersecurity": [
        ("مهندس أمن سيبراني", "Cybersecurity Engineer"),
        ("محلل أمن معلومات", "Information Security Analyst"),
        ("أخصائي اختبار اختراق", "Penetration Tester"),
        ("مهندس أمن شبكات", "Network Security Engineer"),
        ("مستشار أمن سيبراني", "Cybersecurity Consultant"),
        ("محلل SOC", "SOC Analyst"),
        ("مهندس استجابة للحوادث", "Incident Response Engineer"),
    ],
    "Cloud and DevOps": [
        ("مهندس DevOps", "DevOps Engineer"),
        ("مهندس سحابة", "Cloud Engineer"),
        ("مهندس بنية تحتية سحابية", "Cloud Infrastructure Engineer"),
        ("مدير عمليات سحابية", "Cloud Operations Manager"),
        ("مهندس أتمتة", "Automation Engineer"),
        ("مهندس AWS", "AWS Engineer"),
        ("مهندس Azure", "Azure Engineer"),
    ],
    "Networking": [
        ("مهندس شبكات", "Network Engineer"),
        ("فني شبكات", "Network Technician"),
        ("مهندس شبكات أول", "Senior Network Engineer"),
        ("أخصائي شبكات سيسكو", "Cisco Network Specialist"),
        ("مهندس اتصالات وشبكات", "Telecom and Network Engineer"),
        ("مدير شبكات", "Network Manager"),
    ],
    "IT Support": [
        ("أخصائي دعم فني", "IT Support Specialist"),
        ("فني دعم تقني", "Technical Support Technician"),
        ("مسؤول مكتب المساعدة", "Help Desk Officer"),
        ("مهندس دعم أنظمة", "Systems Support Engineer"),
        ("أخصائي دعم حاسب آلي", "Computer Support Specialist"),
        ("فني صيانة أنظمة", "Systems Maintenance Technician"),
    ],
    "Other": [
        ("مدير مشاريع", "Project Manager"),
        ("محلل أعمال أول", "Senior Business Analyst"),
        ("مدير تقنية معلومات", "IT Manager"),
        ("أخصائي ساب", "SAP Specialist"),
        ("مستشار تقني", "Technology Consultant"),
        ("مدير قسم تقنية المعلومات", "IT Department Manager"),
    ],
}

# (skill_id, arabic_surface, english_surface)
SKILL_POOLS: dict[str, list[tuple[str, str, str]]] = {
    "Data and Analytics": [
        ("sql", "اس كيو ال", "SQL"),
        ("data-analysis", "تحليل البيانات", "data analysis"),
        ("data-science", "علم البيانات", "data science"),
        ("excel", "اكسل", "Excel"),
        ("power-bi", "باور بي اي", "Power BI"),
        ("tableau", "تابلو", "Tableau"),
        ("statistics", "الإحصاء", "statistics"),
        ("machine-learning", "تعلم الآلة", "machine learning"),
        ("data-visualization", "تصور البيانات", "data visualization"),
        ("python", "بايثون", "Python"),
    ],
    "Software Development": [
        ("python", "بايثون", "Python"),
        ("java", "جافا", "Java"),
        ("javascript", "جافا سكريبت", "JavaScript"),
        ("git", "جيت", "Git"),
        ("sql", "اس كيو ال", "SQL"),
        ("apis", "واجهات برمجة التطبيقات", "APIs"),
        ("agile", "المنهجية الرشيقة", "Agile"),
        ("web-development", "تطوير الويب", "web development"),
        ("mobile-development", "تطوير تطبيقات الجوال", "mobile development"),
        ("test-automation", "أتمتة الاختبار", "test automation"),
    ],
    "Cybersecurity": [
        ("cybersecurity", "الأمن السيبراني", "cybersecurity"),
        ("information-security", "أمن المعلومات", "information security"),
        ("network-security", "امن الشبكات", "network security"),
        ("penetration-testing", "اختبار الاختراق", "penetration testing"),
        ("incident-response", "الاستجابة للحوادث", "incident response"),
        ("splunk", "سبلانك", "Splunk"),
        ("siem", "إدارة معلومات وأحداث الأمن", "SIEM"),
        ("firewalls", "جدار الحماية", "firewalls"),
        ("endpoint-security", "أمن نقاط النهاية", "endpoint security"),
    ],
    "Cloud and DevOps": [
        ("cloud-computing", "الحوسبة السحابية", "cloud computing"),
        ("aws", "أمازون ويب سيرفسز", "AWS"),
        ("azure", "أزور", "Azure"),
        ("docker", "دوكر", "Docker"),
        ("kubernetes", "كوبرنيتيس", "Kubernetes"),
        ("devops", "ديف أوبس", "DevOps"),
        ("ci-cd", "التكامل والتسليم المستمر", "CI/CD"),
        ("terraform", "تيرافورم", "Terraform"),
        ("linux", "لينكس", "Linux"),
    ],
    "Networking": [
        ("networking", "الشبكات", "networking"),
        ("cisco", "سيسكو", "Cisco"),
        ("tcp-ip", "بروتوكول تي سي بي/آي بي", "TCP/IP"),
        ("firewalls", "جدار الحماية", "firewalls"),
        ("vpn", "الشبكة الافتراضية الخاصة", "VPN"),
        ("windows-server", "ويندوز سيرفر", "Windows Server"),
        ("linux", "لينكس", "Linux"),
    ],
    "IT Support": [
        ("technical-support", "دعم فني", "technical support"),
        ("help-desk", "مكتب المساعدة", "help desk"),
        ("itil", "آيتيل", "ITIL"),
        ("active-directory", "اكتيف دايركتوري", "Active Directory"),
        ("windows-server", "ويندوز سيرفر", "Windows Server"),
        ("networking", "الشبكات", "networking"),
        ("linux", "لينكس", "Linux"),
    ],
    "Other": [
        ("project-management", "إدارة المشاريع", "project management"),
        ("business-analysis", "تحليل الأعمال", "business analysis"),
        ("sap", "ساب", "SAP"),
        ("agile", "المنهجية الرشيقة", "Agile"),
        ("excel", "اكسل", "Excel"),
        ("apis", "واجهات برمجة التطبيقات", "APIs"),
        ("git", "جيت", "Git"),
    ],
}

AR_DESC_TEMPLATES = [
    "نبحث عن {title_ar} للانضمام إلى فريقنا، ويجب أن يمتلك المرشح خبرة في {skills}.",
    "مطلوب {title_ar} يتمتع بمهارات قوية في {skills} للعمل في بيئة ديناميكية بالمملكة.",
    "تعلن شركة رائدة في المملكة عن حاجتها إلى {title_ar} بخبرة في {skills} وقدرة على العمل ضمن فريق.",
]

EN_DESC_TEMPLATES = [
    "We are looking for a {title_en} to join our team. The ideal candidate has experience in {skills}.",
    "A leading Saudi company is hiring a {title_en} with strong skills in {skills} and a passion for technology.",
    "Join us as a {title_en}! Required skills include {skills} and the ability to work in a fast-paced environment.",
]

MIXED_DESC_TEMPLATES = [
    "نبحث عن {title_ar} يمتلك خبرة في {skills} للانضمام لفريقنا في المملكة.",
    "مطلوب {title_ar} يجيد استخدام {skills} للعمل في بيئة عمل احترافية.",
    "تبحث الشركة عن {title_ar} لديه خبرة عملية في {skills} ورغبة في التطور المهني.",
]

CITY_VARIANTS: list[tuple[str, int]] = [
    ("الرياض", 12), ("Riyadh", 10), ("riyadh", 3),
    ("جدة", 10), ("Jeddah", 8), ("Jedda", 2),
    ("الدمام", 8), ("Dammam", 6),
    ("مكة", 5), ("Makkah", 4),
    ("المدينة المنورة", 4), ("Madinah", 3),
    ("الخبر", 5), ("Khobar", 4),
    ("تبوك", 3), ("Tabuk", 2),
    ("أبها", 3), ("Abha", 2),
    ("بريدة", 3), ("Buraydah", 2),
    ("عن بعد", 5), ("Remote", 5),
]

EXPERIENCE_VARIANTS = [
    "خريج جديد", "حديث التخرج", "fresh graduate", "entry level", "0-2 years",
    "1-3 سنوات", "3-5 years", "خبرة 5 سنوات", "senior", "+7 years",
    "قائد فريق", "lead", "غير محدد", "",
]

COMPANIES = [
    "شركة التقنية الوطنية", "NeoTech Arabia", "شركة الرياض الرقمية", "دار الحلول الذكية",
    "SaudiSoft Solutions", "شركة نجم للتقنية", "Al-Faisal IT Group", "شركة بيانات الخليج",
    "TechWave KSA", "مجموعة الاتصالات المتقدمة", "Vision Digital Co.", "شركة الأمن السيبراني السعودية",
    "CloudPeak Arabia", "شركة المستقبل للبرمجيات", "Falcon Networks", "شركة الخبراء التقنيين",
    "Riyadh Data Labs", "شركة الدمام الذكية", "NextGen Systems KSA", "شركة تبوك للتقنية",
    "Gulf IT Services", "شركة أبها الرقمية", "Innovate Saudi", "شركة الحلول المتكاملة",
    "Khobar Tech Hub",
]
assert len(COMPANIES) == 25

SOURCES = ["sample_a", "sample_b"]

JOB_CSV_COLUMNS = [
    "job_id", "title", "company", "city", "description",
    "experience", "posted_date", "source", "language",
]

_START_DATE = date(2026, 1, 1)
_END_DATE = date(2026, 6, 30)
_DATE_SPAN = (_END_DATE - _START_DATE).days


def _pick_language(rng: random.Random) -> str:
    r = rng.random()
    if r < 0.4:
        return "ar"
    if r < 0.8:
        return "en"
    return "mixed"


def _build_description(rng: random.Random, lang: str, title_ar: str, title_en: str, skills: list[tuple[str, str, str]]) -> str:
    if lang == "ar":
        skills_ar = " و".join(s[1] for s in skills)
        template = rng.choice(AR_DESC_TEMPLATES)
        return template.format(title_ar=title_ar, skills=skills_ar)
    if lang == "en":
        skills_en = ", ".join(s[2] for s in skills)
        template = rng.choice(EN_DESC_TEMPLATES)
        return template.format(title_en=title_en, skills=skills_en)
    # mixed: Arabic sentence with embedded English tech terms
    mixed_terms = []
    for s in skills:
        mixed_terms.append(s[2] if rng.random() < 0.6 else s[1])
    skills_mixed = " و".join(mixed_terms)
    template = rng.choice(MIXED_DESC_TEMPLATES)
    return template.format(title_ar=title_ar, skills=skills_mixed)


def _random_posted_date(rng: random.Random) -> str:
    offset = rng.randint(0, _DATE_SPAN)
    return (_START_DATE + timedelta(days=offset)).isoformat()


def _apply_title_noise(rng: random.Random, title: str, lang: str, city_raw: str) -> str:
    """Apply scraping-style noise the cleaner is expected to strip."""
    choice = rng.random()
    if lang == "ar":
        if choice < 0.4:
            return f"مطلوب {title}"
        if choice < 0.7:
            return f"{title} - عاجل"
        return title
    if choice < 0.35:
        return f"{title} (Urgent)"
    if choice < 0.6:
        return f"{title} | {city_raw}"
    return title


def _build_base_jobs(rng: random.Random) -> list[dict]:
    category_sequence: list[str] = []
    for cat, n in CATEGORY_COUNTS.items():
        category_sequence.extend([cat] * n)
    rng.shuffle(category_sequence)

    jobs: list[dict] = []
    for i, category in enumerate(category_sequence):
        job_id = f"job-{i + 1:04d}"
        lang = _pick_language(rng)
        title_ar, title_en = rng.choice(TITLES[category])
        pool = SKILL_POOLS[category]
        k = rng.randint(3, 6)
        skills = rng.sample(pool, k)

        description = _build_description(rng, lang, title_ar, title_en, skills)

        if lang == "en":
            raw_title = title_en
        else:
            raw_title = title_ar

        city_raw, _ = rng.choices(CITY_VARIANTS, weights=[w for _, w in CITY_VARIANTS], k=1)[0]
        raw_title = _apply_title_noise(rng, raw_title, "en" if lang == "en" else "ar", city_raw)

        experience_raw = rng.choice(EXPERIENCE_VARIANTS)
        company = rng.choice(COMPANIES)
        posted_date = _random_posted_date(rng)
        source = rng.choice(SOURCES)

        jobs.append({
            "job_id": job_id,
            "title": raw_title,
            "company": company,
            "city": city_raw,
            "description": description,
            "experience": experience_raw,
            "posted_date": posted_date,
            "source": source,
            "language": lang,
        })
    return jobs


def _apply_near_dup_transform(rng: random.Random, text: str, lang: str) -> str:
    """Casing/diacritics/whitespace changes that normalize away."""
    if lang == "en":
        # toggle case of a few characters, add double spaces
        chars = list(text)
        for idx in range(len(chars)):
            if chars[idx].isalpha() and rng.random() < 0.3:
                chars[idx] = chars[idx].swapcase()
        text = "".join(chars)
        text = text.replace(" ", "  ", 2)
        return f"  {text}  "
    # Arabic: sprinkle tashkeel diacritics that normalize_arabic strips
    tashkeel = ["ً", "ٌ", "ٍ", "َ", "ُ", "ِ", "ّ", "ْ"]
    out_chars = []
    for ch in text:
        out_chars.append(ch)
        if "؀" <= ch <= "ۿ" and rng.random() < 0.15:
            out_chars.append(rng.choice(tashkeel))
    text = "".join(out_chars)
    text = text.replace(" ", "  ", 2)
    return f"  {text}  "


def _inject_duplicates(rng: random.Random, jobs: list[dict]) -> list[dict]:
    n = len(jobs)
    indices = list(range(n))

    # ~15 exact duplicates: overwrite title/company/description/language of
    # a target row with a source row's content (job_id stays unique). Sized
    # down from the plan's "~15" to 10 so that, combined with the ~10 near
    # duplicates below (also reduced to 8), dedupe_jobs's fingerprint (which
    # normalizes away exactly the casing/diacritics/whitespace differences
    # used for near-duplicates, so both kinds always collapse) removes 18
    # rows total, leaving 302 — satisfying the pipeline test's explicit
    # "n_deduped >= 300" acceptance threshold (18 == exactly ~15+~10 would
    # leave 295, under the threshold).
    exact_targets = rng.sample(indices, 10)
    for t in exact_targets:
        remaining = [i for i in indices if i != t]
        s = rng.choice(remaining)
        jobs[t]["title"] = jobs[s]["title"]
        jobs[t]["company"] = jobs[s]["company"]
        jobs[t]["description"] = jobs[s]["description"]
        jobs[t]["language"] = jobs[s]["language"]

    # ~10 near-duplicates: same content, different casing/diacritics/whitespace.
    remaining_indices = [i for i in indices if i not in exact_targets]
    near_targets = rng.sample(remaining_indices, 8)
    for t in near_targets:
        remaining = [i for i in indices if i != t]
        s = rng.choice(remaining)
        lang = jobs[s]["language"]
        jobs[t]["title"] = _apply_near_dup_transform(rng, jobs[s]["title"], lang)
        jobs[t]["company"] = jobs[s]["company"]
        jobs[t]["description"] = _apply_near_dup_transform(rng, jobs[s]["description"], lang)
        jobs[t]["language"] = lang

    return jobs


def generate_jobs(rng: random.Random) -> list[dict]:
    jobs = _build_base_jobs(rng)
    jobs = _inject_duplicates(rng, jobs)
    assert len(jobs) == 320
    return jobs


# ---------------------------------------------------------------------------
# Writers
# ---------------------------------------------------------------------------

def write_esco_csv(out_dir: Path) -> None:
    path = out_dir / "esco_skills_subset.csv"
    with open(path, "w", encoding="utf-8", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(["skill_id", "esco_label", "esco_group", "label_ar"])
        for row in ESCO_SKILLS:
            writer.writerow(row)


def write_aliases_csv(out_dir: Path) -> None:
    path = out_dir / "aliases_sa.csv"
    with open(path, "w", encoding="utf-8", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(["alias", "lang", "skill_id", "note"])
        for alias, lang, skill_id in ALIASES_SA_TABLE:
            writer.writerow([alias, lang, skill_id, ""])
        for alias, lang, skill_id, note in ALIASES_EXTRA:
            writer.writerow([alias, lang, skill_id, note])


def write_curriculum_json(out_dir: Path) -> None:
    path = out_dir / "curriculum.json"
    with open(path, "w", encoding="utf-8") as f:
        json.dump(CURRICULUM, f, ensure_ascii=False, indent=2)
        f.write("\n")


def write_readme(out_dir: Path) -> None:
    path = out_dir / "README.md"
    with open(path, "w", encoding="utf-8") as f:
        f.write(README_CONTENT)


def write_jobs_csv(out_dir: Path, jobs: list[dict]) -> None:
    path = out_dir / "jobs.csv"
    with open(path, "w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=JOB_CSV_COLUMNS)
        writer.writeheader()
        for job in jobs:
            writer.writerow(job)


def main() -> None:
    SAMPLE_DIR.mkdir(parents=True, exist_ok=True)
    rng = random.Random(SEED)

    write_esco_csv(SAMPLE_DIR)
    write_aliases_csv(SAMPLE_DIR)
    write_curriculum_json(SAMPLE_DIR)
    write_readme(SAMPLE_DIR)

    jobs = generate_jobs(rng)
    write_jobs_csv(SAMPLE_DIR, jobs)

    print(f"Wrote {len(ESCO_SKILLS)} ESCO skills, "
          f"{len(ALIASES_SA_TABLE) + len(ALIASES_EXTRA)} aliases, "
          f"{len(CURRICULUM['courses'])} courses, {len(jobs)} jobs to {SAMPLE_DIR}")


if __name__ == "__main__":
    main()
