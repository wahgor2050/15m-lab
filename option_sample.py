"""Offline 15-minute chain sampling exercise, no network or token."""
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

def label(request, session_open, session_close):
    # Use timezone-aware exchange calendar bounds, including early closes.
    if any(t.tzinfo is None for t in (request, session_open, session_close)):
        raise ValueError("Require timezone")
    slot = request.replace(minute=request.minute//15*15, second=0,
                           microsecond=0)
    return slot if session_open <= slot < session_close else None

def plan(root, today, following_session, listed):
    if root not in {"SPY", "XSP"}:
        raise ValueError("Wrong root")
    # Send each request separately, following next_page_token until exhausted.
    for expiry in (today, following_session):
        if expiry not in listed:
            yield "EXPIRY_NOT_LISTED", expiry
        else:
            yield "/v1beta1/options/snapshots/"+root, dict(
                root_symbol=root, expiration_date=expiry, feed="indicative", limit=1000)

if __name__ == "__main__":
    start = datetime(2026, 12, 11, 9, 30, tzinfo=ZoneInfo("America/New_York"))
    end = start.replace(hour=16, minute=0)
    for minutes in (2, 34):
        print(label(start+timedelta(minutes=minutes), start, end))
    for root in ("SPY", "XSP"):
        print(list(plan(root, "2026-12-11", "2026-12-14", {"2026-12-11"})))
