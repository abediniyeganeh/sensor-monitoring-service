import codecs
import csv
import logging
import sqlite3
from typing import Optional

from fastapi import APIRouter, Depends, File, HTTPException, Query, UploadFile, status

from app import crud
from app.csv_importer import process_csv_import
from app.database import get_db
from app.schemas import CSVImportResponse, ReadingCreate, ReadingResponse
from app.validators import is_suspicious

router = APIRouter(prefix="/readings", tags=["Readings"])
logger = logging.getLogger(__name__)


@router.post("/", response_model=ReadingResponse, status_code=status.HTTP_201_CREATED)
def add_reading(
    reading: ReadingCreate,
    connection: sqlite3.Connection = Depends(get_db),
):
    try:
        saved = crud.create_reading(connection, reading)
        if is_suspicious(reading.value):
            logger.warning(
                "Suspicious measurement stored: sensor_id=%s value=%s",
                reading.sensor_id, reading.value,
            )
        else:
            logger.info("Reading stored: sensor_id=%s", reading.sensor_id)
        return saved
    except sqlite3.Error:
        logger.exception("Database error while creating a reading")
        raise HTTPException(500, detail="امکان ذخیره‌سازی داده وجود ندارد.")


@router.get("/", response_model=list[ReadingResponse])
def read_readings(
    sensor_id: Optional[str] = None,
    limit: int = Query(default=100, ge=1, le=1000),
    connection: sqlite3.Connection = Depends(get_db),
):
    try:
        return crud.list_readings(connection, sensor_id=sensor_id, limit=limit)
    except sqlite3.Error:
        logger.exception("Database error while listing readings")
        raise HTTPException(500, detail="دریافت داده‌ها با خطا مواجه شد.")


@router.post("/import", response_model=CSVImportResponse)
def import_readings(
    file: UploadFile = File(...),
    mode: str = Query(default="partial"),
    connection: sqlite3.Connection = Depends(get_db),
):
    if not file.filename or not file.filename.lower().endswith(".csv"):
        raise HTTPException(400, detail="لطفاً یک فایل با پسوند CSV ارسال کنید.")

    text_stream = codecs.getreader("utf-8-sig")(file.file)
    try:
        return process_csv_import(text_stream, connection, mode=mode)
    except (ValueError, UnicodeDecodeError, csv.Error) as error:
        raise HTTPException(status_code=400, detail=str(error))
    except sqlite3.Error:
        logger.exception("Database error during CSV import")
        raise HTTPException(500, detail="ورود گروهی اطلاعات با خطای پایگاه داده مواجه شد.")
    finally:
        file.file.close()
