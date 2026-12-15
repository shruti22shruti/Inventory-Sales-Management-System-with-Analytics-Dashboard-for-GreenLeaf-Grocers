import os
import sqlite3
from flask import current_app, g


SCHEMA_PATH = os.path.join(os.path.dirname(__file__), "schema.sql")


def get_connection(db_path: str) -> sqlite3.Connection:
    """Create a configured SQLite connection with foreign keys and Row factory."""
    conn = sqlite3.connect(db_path, detect_types=sqlite3.PARSE_DECLTYPES)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON;")
    return conn


def get_db() -> sqlite3.Connection:
    """Return the per-request SQLite database connection."""
    if "db" not in g:
        db_path = current_app.config["DATABASE_PATH"]
        g.db = get_connection(db_path)
    return g.db


def close_db(e=None) -> None:
    """Close the per-request SQLite database connection if open."""
    db = g.pop("db", None)
    if db is not None:
        db.close()


def init_db(db_path: str | None = None) -> None:
    """Initialize database tables from schema.sql."""
    if db_path is not None:
        conn = get_connection(db_path)
        try:
            with open(SCHEMA_PATH, "r", encoding="utf-8") as f:
                conn.executescript(f.read())
            conn.commit()
        finally:
            conn.close()
    else:
        db = get_db()
        with open(SCHEMA_PATH, "r", encoding="utf-8") as f:
            db.executescript(f.read())
        db.commit()


def init_app(app) -> None:
    """Register database teardown hooks with the Flask app."""
    app.teardown_appcontext(close_db)
