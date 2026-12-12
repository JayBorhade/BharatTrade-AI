"""Indian cash-market session helpers; holidays are not included here."""
from datetime import datetime, time
from zoneinfo import ZoneInfo

IST = ZoneInfo("Asia/Kolkata")


def market_status(moment: datetime | None = None) -> str:
    now = moment.astimezone(IST) if moment else datetime.now(IST)
    local_time = now.time().replace(tzinfo=None)
    if now.weekday() >= 5:
        return "CLOSED_WEEKEND"
    if local_time < time(9, 15):
        return "PRE_OPEN"
    if local_time <= time(15, 30):
        return "REGULAR_SESSION"
    return "CLOSED"
