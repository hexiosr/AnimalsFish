# Decompiled with PyLingual (https://pylingual.io)
# Internal filename: 'src\\time_utils.py'
# Bytecode version: 3.12.0rc2 (3531)
# Source timestamp: 1970-01-01 00:00:00 UTC (0)

# ***<module>: Failure: Different bytecode
from __future__ import annotations
from datetime import date, datetime, time, timedelta
def get_server_offset_hours(region: str | None=None) -> int:
    """Return the daily reset offset for a region."""
    return 12 if region == 'Global' else 0
def get_game_date(dt: datetime | None=None, region: str | None=None) -> date:
    """Convert a real datetime into the game\'s logical date."""
    dt = dt or datetime.now()
    offset = get_server_offset_hours(region)
    if offset == 0:
        return dt.date()
    else:
        return (dt - timedelta(hours=offset)).date()
def get_current_game_date(region: str | None=None) -> date:
    """Return the current logical game date."""
    return get_game_date(datetime.now(), region)
def get_game_day_start_time(game_date: date, region: str | None=None) -> datetime:
    """Return the inclusive start datetime for a game date."""
    return datetime.combine(game_date, time(0, 0)) + timedelta(hours=get_server_offset_hours(region))
def get_game_day_end_time(game_date: date, region: str | None=None) -> datetime:
    """Return the inclusive end datetime for a game date."""
    return get_game_day_start_time(game_date, region) + timedelta(days=1) - timedelta(microseconds=1)
pass
def get_game_date_range_start_end(game_date_start: date, game_date_end: date, region: str | None) -> tuple[datetime, datetime]:
    """Return the inclusive datetime span for a game-date range."""
    return (get_game_day_start_time(game_date_start, region), get_game_day_end_time(game_date_end, region))