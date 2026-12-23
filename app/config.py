import os
from pathlib import Path
from dotenv import load_dotenv

load_dotenv()

BASE_DIR = Path(__file__).resolve().parent.parent

class Settings:
    GOOGLE_API_KEY: str = os.getenv("GOOGLE_API_KEY", "")
    DATABASE_URL: str = os.getenv("DATABASE_URL", "")
    SCHEMA_FILE_PATH: Path = BASE_DIR / "data" / "db_schema.md"
    GEMINI_MODEL: str = os.getenv("GEMINI_MODEL", "gemini-3.5-flash-lite")
    SQLITE_PATH = BASE_DIR / "data" / "cricket_data.db"

settings = Settings()