from pathlib import Path
import sqlite3
from typing import Generator

DATABASE_PATH = Path(__file__).resolve().parent.parent / "sensors.db"


def get_connection(database_path: Path = DATABASE_PATH) -> sqlite3.Connection:
    """Create a SQLite connection and return rows as dictionary-like objects."""
    connection = sqlite3.connect(database_path)
    connection.row_factory = sqlite3.Row
    connection.execute("PRAGMA foreign_keys = ON")
    return connection


def init_db(database_path: Path = DATABASE_PATH) -> None:
    """Create the readings table if it does not already exist."""
    database_path.parent.mkdir(parents=True, exist_ok=True)

    with get_connection(database_path) as connection:
        connection.execute(
            """
            CREATE TABLE IF NOT EXISTS readings (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                sensor_id TEXT NOT NULL,
                timestamp TEXT NOT NULL,
                value REAL NOT NULL,
                status TEXT NOT NULL
                    CHECK (status IN ('OK', 'WARNING', 'ERROR'))
            )
            """
        )
        connection.execute(
            "CREATE INDEX IF NOT EXISTS idx_readings_sensor_id "
            "ON readings(sensor_id)"
        )


def get_db() -> Generator[sqlite3.Connection, None, None]:
    """FastAPI dependency that provides and closes a database connection."""
    connection = get_connection()
    try:
        yield connection
    finally:
        connection.close()
