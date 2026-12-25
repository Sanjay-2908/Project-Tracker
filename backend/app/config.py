import os
from datetime import date, datetime
from zoneinfo import ZoneInfo

DATABASE_URL = os.getenv("DATABASE_URL", "sqlite:///./tracker.db")
COOKIE_SECURE = os.getenv("COOKIE_SECURE", "0") == "1"  # set 1 when served over HTTPS
TIMEZONE = ZoneInfo(os.getenv("APP_TIMEZONE", "Asia/Kolkata"))
SESSION_DAYS = 7
# Shared only between the web server and this backend. Empty switches company sign-in off.
SSO_SHARED_SECRET = os.getenv("SSO_SHARED_SECRET", "")
if SSO_SHARED_SECRET and len(SSO_SHARED_SECRET) < 32:
    raise RuntimeError("SSO_SHARED_SECRET must be at least 32 characters")
INVITE_DAYS = 7


def today() -> date:
    return datetime.now(TIMEZONE).date()
