#!/usr/bin/env python
"""Run the SkillBridge core pipeline and print the resulting report."""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from skillbridge.config import DB_PATH, SAMPLE_DIR
from skillbridge.pipeline import run_pipeline


def main() -> None:
    parser = argparse.ArgumentParser(description="Run the SkillBridge core pipeline.")
    parser.add_argument("--jobs", default=str(SAMPLE_DIR / "jobs.csv"))
    parser.add_argument("--curriculum", default=str(SAMPLE_DIR / "curriculum.json"))
    parser.add_argument("--db", default=str(DB_PATH))
    args = parser.parse_args()

    report = run_pipeline(args.jobs, args.curriculum, db_path=args.db)

    print("SkillBridge pipeline report")
    print("----------------------------")
    print(f"raw jobs loaded:      {report.n_raw}")
    print(f"jobs after dedupe:    {report.n_deduped}")
    print(f"jobs persisted:       {report.n_jobs}")
    print(f"skill mentions found: {report.n_skills_extracted}")
    print(f"courses persisted:    {report.n_courses}")
    if report.errors:
        print(f"errors ({len(report.errors)}):")
        for err in report.errors:
            print(f"  - {err}")


if __name__ == "__main__":
    main()
