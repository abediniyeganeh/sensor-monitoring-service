import logging
import sqlite3
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status

from app import crud
from app.database import get_db
from app.schemas import ReadingCreate, ReadingResponse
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
                reading.sensor_id,
                reading.value,
            )
        else:
            logger.info("Reading stored: sensor_id=%s", reading.sensor_id)
        return saved
    except sqlite3.Error:
        logger.exception("Database error while creating a reading")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="The reading could not be stored.",
        )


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
        raise HTTPException(
            status_code=500, detail="Readings could not be retrieved."
        )
