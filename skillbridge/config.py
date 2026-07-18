from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT / "data"
SAMPLE_DIR = DATA_DIR / "sample"
DB_PATH = DATA_DIR / "skillbridge.db"
CATEGORIES = ["Data and Analytics", "Software Development", "Cybersecurity",
              "Cloud and DevOps", "Networking", "IT Support", "Other"]
