import sqlite3
from typing import Optional

from app.schemas import ReadingCreate
from app.validators import normalize_timestamp


def create_reading(connection: sqlite3.Connection, reading: ReadingCreate) -> dict:
    cursor = connection.execute(
        """
        INSERT INTO readings (sensor_id, timestamp, value, status)
        VALUES (?, ?, ?, ?)
        """,
        (
            reading.sensor_id,
            normalize_timestamp(reading.timestamp),
            reading.value,
            reading.status,
        ),
    )
    connection.commit()
    row = connection.execute(
        "SELECT * FROM readings WHERE id = ?", (cursor.lastrowid,)
    ).fetchone()
    return dict(row)


def list_readings(
    connection: sqlite3.Connection,
    sensor_id: Optional[str] = None,
    limit: int = 100,
) -> list[dict]:
    if sensor_id:
        rows = connection.execute(
            """SELECT * FROM readings WHERE sensor_id = ?
               ORDER BY id DESC LIMIT ?""",
            (sensor_id, limit),
        ).fetchall()
    else:
        rows = connection.execute(
            "SELECT * FROM readings ORDER BY id DESC LIMIT ?", (limit,)
        ).fetchall()
    return [dict(row) for row in rows]


def list_sensors(connection: sqlite3.Connection) -> list[dict]:
    rows = connection.execute(
        """SELECT sensor_id, COUNT(*) AS reading_count
           FROM readings GROUP BY sensor_id ORDER BY sensor_id"""
    ).fetchall()
    return [dict(row) for row in rows]


def get_sensor(connection: sqlite3.Connection, sensor_id: str) -> Optional[dict]:
    row = connection.execute(
        """
        SELECT sensor_id, COUNT(*) AS reading_count,
               MIN(timestamp) AS first_reading, MAX(timestamp) AS last_reading
        FROM readings WHERE sensor_id = ? GROUP BY sensor_id
        """,
        (sensor_id,),
    ).fetchone()
    return dict(row) if row else None


def get_sensor_statistics(
    connection: sqlite3.Connection, sensor_id: str
) -> Optional[dict]:
    row = connection.execute(
        """
        SELECT sensor_id, COUNT(*) AS total_readings,
               AVG(value) AS mean_value, MIN(value) AS min_value,
               MAX(value) AS max_value,
               SUM(CASE WHEN status = 'OK' THEN 1 ELSE 0 END) AS ok_count,
               SUM(CASE WHEN status = 'WARNING' THEN 1 ELSE 0 END) AS warning_count,
               SUM(CASE WHEN status = 'ERROR' THEN 1 ELSE 0 END) AS error_count,
               SUM(CASE WHEN value < 0 OR value > 100 THEN 1 ELSE 0 END)
                   AS suspicious_count
        FROM readings WHERE sensor_id = ? GROUP BY sensor_id
        """,
        (sensor_id,),
    ).fetchone()
    return dict(row) if row else None


def create_import_staging_table(connection: sqlite3.Connection) -> None:
    """جدول موقت برای اعتبارسنجی و آماده‌سازی ورود گروهی."""
    connection.execute("""
        CREATE TEMP TABLE IF NOT EXISTS csv_import_staging (
            sensor_id TEXT NOT NULL,
            timestamp TEXT NOT NULL,
            value REAL NOT NULL,
            status TEXT NOT NULL,
            row_number INTEGER NOT NULL,
            UNIQUE(sensor_id, timestamp)
        )
    """)
    connection.execute("DELETE FROM csv_import_staging")
    connection.commit()


def reading_exists(
    connection: sqlite3.Connection, sensor_id: str, timestamp
) -> bool:
    timestamp_text = timestamp.isoformat()
    row = connection.execute(
        "SELECT 1 FROM readings WHERE sensor_id = ? AND timestamp = ? LIMIT 1",
        (sensor_id, timestamp_text),
    ).fetchone()
    return row is not None


def stage_import_reading(
    connection: sqlite3.Connection,
    reading: ReadingCreate,
    row_number: int,
) -> bool:
    try:
        connection.execute(
            """
            INSERT INTO csv_import_staging
                (sensor_id, timestamp, value, status, row_number)
            VALUES (?, ?, ?, ?, ?)
            """,
            (
                reading.sensor_id,
                reading.timestamp.isoformat(),
                reading.value,
                reading.status,
                row_number,
            ),
        )
        return True
    except sqlite3.IntegrityError:
        return False


def transfer_staged_readings(connection: sqlite3.Connection) -> int:
    cursor = connection.execute("""
        INSERT INTO readings (sensor_id, timestamp, value, status)
        SELECT sensor_id, timestamp, value, status
        FROM csv_import_staging
        ORDER BY row_number
    """)
    return cursor.rowcount


def commit_import(connection: sqlite3.Connection) -> None:
    connection.commit()


def rollback_import(connection: sqlite3.Connection) -> None:
    connection.rollback()
