"""DepartureReadoutBuilder — format departures into natural spoken text.

Produces plain-text spoken responses for Alexa TTS following the experience
covenant's readout patterns. Handles all edge cases: 0/1/2/3 departures
today, next-day continuation, inline alert annotations, and 12-hour AM/PM
time formatting.

Spoken patterns (from experience covenant):
    "Heading to {Terminal}. Next ferries are {time} {status}, ..."
    "Remaining ferries today are {time} {status}, ..."
    "No more ferries today. First ferries tomorrow are {time} {status}, ..."

Alert annotations:
    On time:   "{time} on time"
    Delayed:   "{time} delayed {N} minutes"
    Cancelled: "{time} cancelled"

Requirement traceability:
    FR-departure_readout.1 (state destination before times)
    FR-departure_readout.2 (up to 3 departures, next-day continuation)
    FR-departure_readout.3 (12-hour AM/PM format)
    FR-departure_readout.4 (no SSML, plain text only)
    FR-alerts.1 (inline alert on every affected departure)
    FR-alerts.2 (cancellations and delays >15 min always surfaced)
    FR-alerts.3 (unaffected departures read as "on time")
    US-4.1, US-4.2, US-4.3, US-4.4, US-5.1, US-5.2, US-5.3
"""

from __future__ import annotations

from typing import TYPE_CHECKING

from charon.models import Departure, DepartureResult, DepartureStatus

if TYPE_CHECKING:
    from datetime import datetime

_MAX_DEPARTURES = 3


def build_readout(
    destination_name: str,
    today_result: DepartureResult,
    tomorrow_departures: list[Departure] | None = None,
) -> str:
    """Build the complete spoken departure readout.

    Args:
        destination_name: Official WSF terminal name for the destination.
        today_result: DepartureResult from the WSF API for today.
        tomorrow_departures: Optional pre-fetched tomorrow's departures
            for next-day continuation.

    Returns:
        Plain-text spoken response string for Alexa TTS.
    """
    today = today_result.departures
    alerts_available = today_result.alerts_available
    today_count = len(today)

    if today_count >= _MAX_DEPARTURES:
        slots = today[:_MAX_DEPARTURES]
        return _format_full_readout(destination_name, slots, alerts_available)

    if today_count > 0:
        return _format_partial_readout(destination_name, today, alerts_available)

    tomorrow = tomorrow_departures or []
    return _format_next_day_readout(destination_name, tomorrow, alerts_available)


def _format_full_readout(
    destination: str,
    departures: list[Departure],
    alerts_available: bool,
) -> str:
    """Format readout when >= 3 departures remain today."""
    preamble = f"Heading to {destination}."
    times = _format_departure_list(departures, alerts_available)
    return f"{preamble} Next ferries are {times}."


def _format_partial_readout(
    destination: str,
    departures: list[Departure],
    alerts_available: bool,
) -> str:
    """Format readout when 1-2 departures remain today."""
    preamble = f"Heading to {destination}."
    times = _format_departure_list(departures, alerts_available)
    return f"{preamble} Remaining ferries today are {times}."


def _format_next_day_readout(
    destination: str,
    tomorrow_departures: list[Departure],
    alerts_available: bool,
) -> str:
    """Format readout when 0 departures remain today — crosses to next day."""
    preamble = f"Heading to {destination}."

    if not tomorrow_departures:
        return f"{preamble} No more ferries today and no departures found for tomorrow."

    slots = tomorrow_departures[:_MAX_DEPARTURES]
    times = _format_departure_list(slots, alerts_available)
    return f"{preamble} No more ferries today. First ferries tomorrow are {times}."


def _format_departure_list(departures: list[Departure], alerts_available: bool) -> str:
    """Format a comma-separated list of departure time+status strings."""
    parts = [_format_single_departure(d, alerts_available) for d in departures]

    if len(parts) == 1:
        return parts[0]
    if len(parts) == 2:
        return f"{parts[0]}, {parts[1]}"
    return ", ".join(parts)


def _format_single_departure(departure: Departure, alerts_available: bool) -> str:
    """Format a single departure as '{time} {status}'.

    When alerts are not available (fetch failed), status annotations are
    omitted — the time is read without a status qualifier.
    """
    time_str = _format_time(departure.departure_time)

    if not alerts_available:
        return time_str

    return f"{time_str} {_format_status(departure)}"


def _format_status(departure: Departure) -> str:
    """Format the status annotation for a single departure."""
    if departure.status == DepartureStatus.CANCELLED:
        return "cancelled"

    if departure.status == DepartureStatus.DELAYED and departure.delay_minutes > 0:
        return f"delayed {departure.delay_minutes} minutes"

    return "on time"


def _format_time(dt: datetime) -> str:
    """Format a datetime into 12-hour AM/PM spoken format.

    Produces natural spoken times: "2:15 PM", "12:00 AM", "5:30 PM".
    No leading zeros on the hour.

    Args:
        dt: A datetime object with hour and minute attributes.

    Returns:
        Time string in "H:MM AM/PM" format.
    """
    hour = dt.hour
    minute = dt.minute

    if hour == 0:
        display_hour = 12
        period = "AM"
    elif hour < 12:
        display_hour = hour
        period = "AM"
    elif hour == 12:
        display_hour = 12
        period = "PM"
    else:
        display_hour = hour - 12
        period = "PM"

    return f"{display_hour}:{minute:02d} {period}"
