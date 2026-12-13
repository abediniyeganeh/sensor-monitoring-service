from datetime import datetime

ALLOWED_STATUSES = {"OK", "WARNING", "ERROR"}
MIN_VALUE = 0
MAX_VALUE = 100


def is_suspicious(value: float) -> bool:
    return value < MIN_VALUE or value > MAX_VALUE

def normalize_timestamp(value: datetime) -> str:
    """زمان معتبر را به قالب ISO 8601 تبدیل می‌کند."""
    return value.isoformat()
