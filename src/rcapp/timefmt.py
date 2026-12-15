"""Display event start times in the venue's local time (AC-3.7)."""

from __future__ import annotations

from datetime import datetime, timezone
from zoneinfo import ZoneInfo

from .defects import Defects


def _fmt(dt: datetime, abbr: str) -> str:
    hour = dt.hour % 12 or 12
    ampm = "AM" if dt.hour < 12 else "PM"
    return f"{dt:%a} {dt.day} {dt:%b %Y}, {hour}:{dt:%M} {ampm} {abbr}"


def venue_time(start_utc: datetime, tz: str, defects: Defects) -> str:
    zone = ZoneInfo(tz)
    if defects.on("D03"):
        # Offset and abbreviation taken from 1 January, i.e. standard time all year.
        jan = datetime(start_utc.year, 1, 1, 12, tzinfo=zone)
        fixed = timezone(jan.utcoffset(), jan.tzname())
        local = start_utc.astimezone(fixed)
        return _fmt(local, jan.tzname() or "")
    local = start_utc.astimezone(zone)
    return _fmt(local, local.tzname() or "")
