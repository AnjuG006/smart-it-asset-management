"""Date rules: everything is evaluated in Indian Standard Time."""
import calendar
from datetime import date, datetime, timedelta
from zoneinfo import ZoneInfo

IST = ZoneInfo("Asia/Kolkata")
ALERT_WINDOW_DAYS = 30

CYCLE_MONTHS = {"Monthly": 1, "Quarterly": 3, "Half-Yearly": 6, "Yearly": 12}


def today_ist() -> date:
    return datetime.now(IST).date()


def alert_window_end() -> date:
    return today_ist() + timedelta(days=ALERT_WINDOW_DAYS)


def _last_day(year: int, month: int) -> int:
    return calendar.monthrange(year, month)[1]


def next_renewal_date(current: date, billing_cycle: str, start: date | None = None) -> date:
    """Add one billing cycle using calendar months, not a fixed number of days.

    A day that does not exist in the target month is clamped to the month's last
    day (31 Jan + 1 month = 28/29 Feb). The start date is used to restore the
    original day afterwards, so that 28 Feb goes back to 31 Mar instead of
    drifting to 28 Mar for good.
    """
    total = current.year * 12 + (current.month - 1) + CYCLE_MONTHS[billing_cycle]
    year, month = divmod(total, 12)
    month += 1

    day = current.day
    was_clamped = current.day == _last_day(current.year, current.month)
    if start is not None and was_clamped and start.day > current.day:
        day = start.day

    return date(year, month, min(day, _last_day(year, month)))
