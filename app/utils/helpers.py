"""Lightweight utility helpers used across the application."""
from datetime import date, datetime, time


def parse_time(time_str: str) -> time:
    """Parse a 'HH:MM' string into a :class:`datetime.time` object."""
    try:
        return datetime.strptime(time_str.strip(), "%H:%M").time()
    except ValueError:
        raise ValueError(
            f"Invalid time format '{time_str}'. Expected HH:MM (e.g. 09:30)."
        )


def parse_date(date_str: str) -> date:
    """Parse a 'YYYY-MM-DD' string into a :class:`datetime.date` object."""
    try:
        return datetime.strptime(date_str.strip(), "%Y-%m-%d").date()
    except ValueError:
        raise ValueError(
            f"Invalid date format '{date_str}'. Expected YYYY-MM-DD (e.g. 2025-07-21)."
        )


def format_time_12h(time_str: str) -> str:
    """Convert 'HH:MM' (24-hour) to a 12-hour formatted string."""
    return parse_time(time_str).strftime("%I:%M %p").lstrip("0")
