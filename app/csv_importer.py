import csv
import sqlite3

from pydantic import ValidationError

from app import crud
from app.schemas import CSVImportResponse, ReadingCreate
from app.validators import is_suspicious

EXPECTED_HEADERS = ["timestamp", "sensor_id", "value", "status"]


def read_csv_rows(file_stream):
    """ردیف‌ها را به‌صورت جریانی (بدون خواندن کل فایل در حافظه) تحویل می‌دهد."""
    reader = csv.DictReader(file_stream, strict=True)
    if reader.fieldnames is None:
        raise ValueError("فایل CSV خالی است یا سرستون ندارد.")
    if reader.fieldnames != EXPECTED_HEADERS:
        raise ValueError(
            "سرستون CSV باید دقیقاً این ترتیب را داشته باشد: "
            "timestamp,sensor_id,value,status"
        )
    found_row = False
    for row in reader:
        found_row = True
        yield reader.line_num, row
    if not found_row:
        raise ValueError("فایل CSV هیچ ردیف داده‌ای ندارد.")


def validate_csv_row(row: dict):
    try:
        if None in row:
            raise ValueError("تعداد ستون‌های ردیف بیشتر از سرستون‌ها است.")
        for header in EXPECTED_HEADERS:
            if row.get(header) is None or not str(row[header]).strip():
                raise ValueError(f"مقدار ستون {header} خالی است.")
        reading = ReadingCreate(
            timestamp=row["timestamp"],
            sensor_id=row["sensor_id"],
            value=row["value"],
            status=row["status"],
        )
        return reading, is_suspicious(reading.value), None
    except (ValueError, TypeError, ValidationError) as error:
        return None, False, str(error)


def process_csv_import(file_stream, connection, mode="partial"):
    if mode not in {"partial", "atomic"}:
        raise ValueError("حالت ورود اطلاعات باید partial یا atomic باشد.")

    result = {
        "total_rows": 0,
        "successful": 0,
        "invalid": 0,
        "duplicates": 0,
        "suspicious": 0,
        "errors": [],
    }

    try:
        crud.create_import_staging_table(connection)
        connection.execute("BEGIN IMMEDIATE")

        for row_number, row in read_csv_rows(file_stream):
            result["total_rows"] += 1
            reading, suspicious, error = validate_csv_row(row)

            if error:
                result["invalid"] += 1
                result["errors"].append({"row": row_number, "reason": error})
                continue

            if suspicious:
                result["suspicious"] += 1

            if crud.reading_exists(
                connection, reading.sensor_id, reading.timestamp
            ):
                result["duplicates"] += 1
                result["errors"].append({
                    "row": row_number,
                    "reason": "این رکورد از قبل در پایگاه داده وجود دارد.",
                })
                continue

            if not crud.stage_import_reading(connection, reading, row_number):
                result["duplicates"] += 1
                result["errors"].append({
                    "row": row_number,
                    "reason": "این رکورد در خود فایل CSV تکراری است.",
                })

        if mode == "atomic" and (
            result["invalid"] > 0 or result["duplicates"] > 0
        ):
            crud.rollback_import(connection)
            return CSVImportResponse(**result)

        result["successful"] = crud.transfer_staged_readings(connection)
        crud.commit_import(connection)
        return CSVImportResponse(**result)

    except Exception:
        crud.rollback_import(connection)
        raise
