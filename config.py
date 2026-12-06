"""Central configuration. Credentials come from environment variables / .env (never hardcoded)."""
import os
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RAW_DIR = Path(os.getenv("RAW_DIR", ROOT / "data" / "raw"))
PROCESSED_DIR = ROOT / "data" / "processed"
FIG_DIR = ROOT / "reports" / "figures"

try:  # optional: load .env if python-dotenv is installed
    from dotenv import load_dotenv
    load_dotenv(ROOT / ".env")
except ImportError:
    pass


def get_db_url() -> str:
    """Build the SQLAlchemy URL from env vars. Defaults to a local SQLite file so the project runs anywhere."""
    if os.getenv("DB_URL"):
        return os.environ["DB_URL"]
    if os.getenv("DB_ENGINE", "sqlite").lower() == "mysql":
        user, pwd = os.getenv("DB_USER", "root"), os.getenv("DB_PASSWORD", "")
        host, port = os.getenv("DB_HOST", "localhost"), os.getenv("DB_PORT", "3306")
        name = os.getenv("DB_NAME", "cart2insights")
        return f"mysql+pymysql://{user}:{pwd}@{host}:{port}/{name}"
    return f"sqlite:///{ROOT / 'cart2insights.db'}"
