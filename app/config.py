import os
from pathlib import Path
from dotenv import load_dotenv

load_dotenv()

BASE_DIR = Path(__file__).resolve().parent.parent

class Settings:
    GOOGLE_API_KEY: str = os.getenv("GOOGLE_API_KEY", "")
    DATABASE_URL: str = os.getenv("DATABASE_URL", "")
    SCHEMA_FILE_PATH: Path = BASE_DIR / "data" / "db_schema.md"
    GEMINI_MODEL: str = "gemini-3.6-flash"

settings = Settings()