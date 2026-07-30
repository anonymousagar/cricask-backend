from sqlalchemy import create_engine, text
from app.config import settings

engine = create_engine(settings.DATABASE_URL) if settings.DATABASE_URL else None

def execute_sql(query: str) -> list[dict]:
    """Executes a SQL query and returns rows as a list of dicts."""
    if not engine:
        print("Notice: DATABASE_URL is not configured.")
        return []
        
    try:
        with engine.connect() as connection:
            result_proxy = connection.execute(text(query))
            columns = result_proxy.keys()
            return [dict(zip(columns, row)) for row in result_proxy.fetchall()]
    except Exception as db_err:
        print(f"Database execution failed: {db_err}")
        return []