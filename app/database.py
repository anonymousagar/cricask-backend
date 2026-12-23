import sqlite3
from contextlib import closing
from pathlib import Path
from time import monotonic

from sqlalchemy import create_engine
from sqlalchemy.engine import make_url

from app.config import settings

url = make_url(settings.DATABASE_URL) if settings.DATABASE_URL else None
use_sqlite = url is None or url.get_backend_name() == "sqlite"
engine = None if use_sqlite else create_engine(url)
MAX_ROWS = 200
entries_path = settings.SQLITE_PATH.with_name("entries.db")


def has_scorecards():
    return url is not None or settings.SQLITE_PATH.is_file()


def coverage_dates():
    with closing(open_cricket_db()) as db:
        dates = {}
        if has_scorecards():
            dates["scorecards"] = db.execute("SELECT MAX(start_date) FROM matches").fetchone()[0]
        if not entries_path.is_file():
            return dates
        has_deliveries = db.execute(
            "SELECT 1 FROM cricsheet.sqlite_master WHERE name='deliveries'"
        ).fetchone()
        if has_deliveries:
            dates["deliveries"] = {
                name: {"first": first, "latest": latest}
                for name, first, latest in db.execute("""
                    SELECT format, MIN(start_date), MAX(start_date)
                    FROM match_innings GROUP BY format
                """)
            }
        dates["entries"] = db.execute(
            "SELECT MAX(start_date) FROM batting_entries WHERE format <> 'IPL'"
        ).fetchone()[0]
    return dates


def open_cricket_db():
    path = settings.SQLITE_PATH
    if url:
        path = Path(url.database.removeprefix("file:"))
    if has_scorecards() or not entries_path.is_file():
        db = sqlite3.connect(path.resolve().as_uri() + "?mode=ro", uri=True)
    else:
        db = sqlite3.connect(":memory:")
    if entries_path.is_file():
        db.execute("ATTACH DATABASE ? AS cricsheet", (entries_path.as_uri() + "?mode=ro",))
    return db


def sqlite_schema() -> str:
    with closing(open_cricket_db()) as db:
        rows = db.execute("""
            SELECT m.name, group_concat(p.name, ', ')
            FROM sqlite_master m JOIN pragma_table_info(m.name) p
            WHERE m.type IN ('table','view')
              AND m.name NOT IN ('scrape_tracker','match_validation_log','sqlite_sequence','fall_of_wickets')
            GROUP BY m.name
        """)
        return "\n".join(f"{name}({columns})" for name, columns in rows)


def allow_read(action, first, second, database, source):
    if action == sqlite3.SQLITE_READ and first in ('scrape_tracker', 'match_validation_log', 'sqlite_master', 'sqlite_schema'):
        return sqlite3.SQLITE_DENY
    if action == sqlite3.SQLITE_FUNCTION and second in ('load_extension', 'writefile', 'readfile'):
        return sqlite3.SQLITE_DENY
    if action in (sqlite3.SQLITE_READ, sqlite3.SQLITE_SELECT, sqlite3.SQLITE_FUNCTION):
        return sqlite3.SQLITE_OK
    return sqlite3.SQLITE_DENY


def execute_sql(query: str) -> list[dict]:
    if use_sqlite:
        with closing(open_cricket_db()) as db:
            db.row_factory = sqlite3.Row
            if hasattr(db, "setlimit"):
                db.setlimit(sqlite3.SQLITE_LIMIT_LENGTH, 1_000_000)
                db.setlimit(sqlite3.SQLITE_LIMIT_SQL_LENGTH, 32_000)
            db.set_authorizer(allow_read)
            deadline = monotonic() + 10
            db.set_progress_handler(lambda: monotonic() > deadline, 10000)
            rows = db.execute(query).fetchmany(MAX_ROWS + 1)
    else:
        with engine.connect() as connection:
            rows = connection.exec_driver_sql(query).mappings().fetchmany(MAX_ROWS + 1)
    if len(rows) > MAX_ROWS:
        raise ValueError("Please narrow the question to at most 200 results.")
    return [dict(row) for row in rows]
