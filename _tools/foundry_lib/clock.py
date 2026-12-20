"""Dates and times in the formats Foundry writes to files."""
from datetime import date, datetime


def today() -> str:
    return date.today().isoformat()


def now() -> str:
    return datetime.now().strftime("%Y-%m-%d %H:%M")
