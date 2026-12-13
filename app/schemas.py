from datetime import datetime
from pydantic import BaseModel, ConfigDict, Field, field_validator


class ReadingCreate(BaseModel):
    sensor_id: str = Field(min_length=1, max_length=100)
    timestamp: datetime
    value: float
    status: str

    @field_validator("sensor_id")
    @classmethod
    def sensor_id_must_not_be_blank(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("sensor_id must not be empty")
        return value

    @field_validator("value")
    @classmethod
    def value_must_be_finite(cls, value: float) -> float:
        if value != value or value in (float("inf"), float("-inf")):
            raise ValueError("value must be a finite number")
        return value

    @field_validator("status")
    @classmethod
    def status_must_be_allowed(cls, value: str) -> str:
        value = value.strip().upper()
        if value not in {"OK", "WARNING", "ERROR"}:
            raise ValueError("status must be OK, WARNING, or ERROR")
        return value


class ReadingResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    sensor_id: str
    timestamp: datetime
    value: float
    status: str


class SensorSummary(BaseModel):
    sensor_id: str
    reading_count: int


class SensorDetails(BaseModel):
    sensor_id: str
    reading_count: int
    first_reading: datetime
    last_reading: datetime


class SensorStatistics(BaseModel):
    sensor_id: str
    total_readings: int
    mean_value: float
    min_value: float
    max_value: float
    ok_count: int
    warning_count: int
    error_count: int
    suspicious_count: int


class CSVImportError(BaseModel):
    row: int
    reason: str


class CSVImportResponse(BaseModel):
    total_rows: int
    successful: int
    invalid: int
    duplicates: int
    suspicious: int
    errors: list[CSVImportError]
