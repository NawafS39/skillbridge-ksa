"""Loading raw jobs and curriculum data with row/shape validation."""
from __future__ import annotations

import json
import logging
from pathlib import Path

import pandas as pd

logger = logging.getLogger(__name__)

REQUIRED_JOB_COLUMNS = [
    "job_id", "title", "company", "city", "description",
    "experience", "posted_date", "source", "language",
]

REQUIRED_PROGRAM_KEYS = ("name_en", "name_ar", "institution")
REQUIRED_COURSE_KEYS = {
    "code", "name_en", "name_ar", "description_en", "description_ar", "level",
}


def load_jobs(path: str | Path) -> pd.DataFrame:
    """Load jobs from a .csv or .json (list of objects) file.

    Validates required columns are present. Rows missing title or
    description are skipped and counted (logged), not raised — one bad row
    must not crash the whole load.
    """
    path = Path(path)
    if path.suffix == ".csv":
        df = pd.read_csv(path, dtype=str, keep_default_na=False)
    elif path.suffix == ".json":
        with open(path, encoding="utf-8") as f:
            records = json.load(f)
        df = pd.DataFrame(records)
        df = df.astype(str)
    else:
        raise ValueError(f"Unsupported jobs file type: {path.suffix!r} (expected .csv or .json)")

    missing_cols = [c for c in REQUIRED_JOB_COLUMNS if c not in df.columns]
    if missing_cols:
        raise ValueError(f"jobs file {path} missing required columns: {missing_cols}")

    bad_count = 0
    good_row_indices = []
    for idx, row in df.iterrows():
        title = str(row.get("title", "")).strip()
        description = str(row.get("description", "")).strip()
        if not title or title.lower() == "nan" or not description or description.lower() == "nan":
            bad_count += 1
            logger.warning(
                "Skipping row %s (job_id=%s): missing title or description",
                idx, row.get("job_id"),
            )
            continue
        good_row_indices.append(idx)

    result = df.loc[good_row_indices].reset_index(drop=True)
    if bad_count:
        logger.info("Skipped %d bad job rows out of %d from %s", bad_count, len(df), path)
    return result


def load_curriculum(path: str | Path) -> dict:
    """Load the curriculum JSON file, validating its shape."""
    path = Path(path)
    with open(path, encoding="utf-8") as f:
        data = json.load(f)

    if "program" not in data or "courses" not in data:
        raise ValueError(f"curriculum file {path} must contain 'program' and 'courses' keys")

    program = data["program"]
    missing_program_keys = [k for k in REQUIRED_PROGRAM_KEYS if k not in program]
    if missing_program_keys:
        raise ValueError(f"curriculum program missing required keys: {missing_program_keys}")

    for i, course in enumerate(data["courses"]):
        missing = REQUIRED_COURSE_KEYS - course.keys()
        if missing:
            raise ValueError(f"curriculum course #{i} missing keys: {sorted(missing)}")

    return data
