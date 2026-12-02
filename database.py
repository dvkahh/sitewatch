
import sqlite3
from contextlib import contextmanager
from config import Config


@contextmanager
def get_db():
    conn = sqlite3.connect(
        Config.DATABASE_PATH,
        timeout=10
    )

    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")

    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def init_db():
    with get_db() as conn:
        conn.execute("PRAGMA journal_mode = WAL")

        conn.executescript("""
            CREATE TABLE IF NOT EXISTS websites (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                url TEXT UNIQUE NOT NULL,
                created_at TEXT DEFAULT CURRENT_TIMESTAMP
            );

            CREATE TABLE IF NOT EXISTS checks (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                website_id INTEGER NOT NULL,
                status TEXT NOT NULL
                    CHECK(status IN ('UP', 'SLOW', 'DOWN')),
                response_time REAL,
                status_code INTEGER,
                error TEXT,
                checked_at TEXT DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (website_id)
                    REFERENCES websites(id)
                    ON DELETE CASCADE
            );

            CREATE TABLE IF NOT EXISTS incidents (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                website_id INTEGER NOT NULL,
                status TEXT NOT NULL,
                error TEXT,
                ai_explanation TEXT,
                started_at TEXT DEFAULT CURRENT_TIMESTAMP,
                resolved_at TEXT,
                FOREIGN KEY (website_id)
                    REFERENCES websites(id)
                    ON DELETE CASCADE
            );

            CREATE INDEX IF NOT EXISTS idx_checks_website
                ON checks(website_id, id DESC);

            CREATE INDEX IF NOT EXISTS idx_incidents_website
                ON incidents(website_id, resolved_at);
        """)


if __name__ == "__main__":
    init_db()
    print("Database initialized successfully.")
