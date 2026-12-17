from datetime import datetime, timedelta
from typing import Optional

BUSINESS_START_HOUR = 9
BUSINESS_END_HOUR = 18


def _move_to_business_hours(dt: datetime) -> datetime:
    """Adjust a datetime to fall within Mon-Fri, 09:00-18:00."""
    while dt.weekday() >= 5:  # Saturday=5, Sunday=6
        dt = (dt + timedelta(days=1)).replace(hour=BUSINESS_START_HOUR, minute=0, second=0, microsecond=0)

    if dt.hour < BUSINESS_START_HOUR:
        dt = dt.replace(hour=BUSINESS_START_HOUR, minute=0, second=0, microsecond=0)
    elif dt.hour >= BUSINESS_END_HOUR:
        dt = (dt + timedelta(days=1)).replace(hour=BUSINESS_START_HOUR, minute=0, second=0, microsecond=0)
        while dt.weekday() >= 5:
            dt = (dt + timedelta(days=1)).replace(hour=BUSINESS_START_HOUR, minute=0, second=0, microsecond=0)

    return dt


def suggest_callback(tier: str, now: Optional[datetime] = None) -> Optional[str]:
    """Return ISO timestamp for proposed callback based on tier rules."""
    base = now or datetime.now()
    if tier == "CHAUD":
        target = base + timedelta(hours=2)
        return _move_to_business_hours(target).isoformat(timespec="minutes")
    if tier == "TIEDE":
        target = base + timedelta(hours=48)
        return _move_to_business_hours(target).isoformat(timespec="minutes")
    return None