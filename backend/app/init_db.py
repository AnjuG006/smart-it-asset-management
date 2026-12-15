"""Create the tables (and optionally load sample data) without needing psql.

    python -m app.init_db          # schema only
    python -m app.init_db --seed   # schema + sample data

WARNING: drops and recreates all tables.
"""
import sys

from .config import BACKEND_DIR
from .database import engine

DB_DIR = BACKEND_DIR.parent / "db"


def run_sql_file(name: str) -> None:
    sql = (DB_DIR / name).read_text(encoding="utf-8")
    connection = engine.raw_connection()
    try:
        # The psycopg connection runs a multi-statement script in one call.
        connection.driver_connection.execute(sql)
        connection.commit()
    finally:
        connection.close()


if __name__ == "__main__":
    run_sql_file("schema.sql")
    print("Schema created.")
    if "--seed" in sys.argv:
        run_sql_file("seed.sql")
        print("Sample data loaded.")
