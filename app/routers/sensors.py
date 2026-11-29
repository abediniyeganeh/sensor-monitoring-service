import logging
import sqlite3

from fastapi import APIRouter, Depends, HTTPException

from app import crud
from app.database import get_db
from app.schemas import SensorDetails, SensorStatistics, SensorSummary

router = APIRouter(prefix="/sensors", tags=["Sensors"])
logger = logging.getLogger(__name__)


@router.get("/", response_model=list[SensorSummary])
def read_sensors(connection: sqlite3.Connection = Depends(get_db)):
    try:
        return crud.list_sensors(connection)
    except sqlite3.Error:
        logger.exception("Database error while listing sensors")
        raise HTTPException(status_code=500, detail="Sensors could not be retrieved.")


@router.get("/{sensor_id}", response_model=SensorDetails)
def read_sensor(
    sensor_id: str,
    connection: sqlite3.Connection = Depends(get_db),
):
    try:
        sensor = crud.get_sensor(connection, sensor_id)
    except sqlite3.Error:
        logger.exception("Database error while retrieving sensor")
        raise HTTPException(status_code=500, detail="Sensor could not be retrieved.")

    if sensor is None:
        raise HTTPException(status_code=404, detail="Sensor not found.")
    return sensor


@router.get("/{sensor_id}/statistics", response_model=SensorStatistics)
def read_sensor_statistics(
    sensor_id: str,
    connection: sqlite3.Connection = Depends(get_db),
):
    try:
        statistics = crud.get_sensor_statistics(connection, sensor_id)
    except sqlite3.Error:
        logger.exception("Database error while calculating sensor statistics")
        raise HTTPException(status_code=500, detail="Statistics could not be calculated.")

    if statistics is None:
        raise HTTPException(
            status_code=404,
            detail="No readings found for this sensor.",
        )
    return statistics
