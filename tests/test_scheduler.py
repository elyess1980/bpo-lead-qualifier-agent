from datetime import datetime
from src.scheduler import suggest_callback


def test_chaud_within_business_hours():
    now = datetime(2026, 12, 17, 10, 0)  # Thursday 10:00
    assert suggest_callback("CHAUD", now=now) == "2026-12-17T12:00"


def test_chaud_after_hours_moves_to_next_business_day():
    now = datetime(2026, 12, 18, 17, 0)  # Friday 17:00 -> +2h = 19:00 -> Monday 09:00
    assert suggest_callback("CHAUD", now=now) == "2026-12-21T09:00"


def test_tiede_adds_48h_and_skips_weekend():
    now = datetime(2026, 12, 17, 11, 0)  # Thursday 11:00 -> +48h = Saturday -> Monday 09:00
    assert suggest_callback("TIEDE", now=now) == "2026-12-21T09:00"


def test_froid_returns_none():
    now = datetime(2026, 12, 17, 10, 0)
    assert suggest_callback("FROID", now=now) is None