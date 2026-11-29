from datetime import datetime


ALLOWED_STATUSES = {"OK", "WARNING", "ERROR"}
MIN_VALUE = 0
MAX_VALUE = 100


def is_suspicious(value: float) -> bool:
    """Return True when a measurement is outside the accepted range."""
    return value < MIN_VALUE or value > MAX_VALUE


def normalize_timestamp(value: datetime) -> str:
    """Store a validated datetime in ISO 8601 format."""
    return value.isoformat()
