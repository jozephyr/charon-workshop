"""Shared pytest fixtures for Charon test suite.

Provides sample terminal data, colloquial name mappings, WSF API responses,
and Alexa request objects used across unit and integration tests.
"""

from __future__ import annotations

from datetime import UTC, datetime, timedelta
from typing import Any

import pytest

from charon.models import (
    Alert,
    AlertType,
    Departure,
    DepartureResult,
    DepartureStatus,
    Terminal,
)

# ---------------------------------------------------------------------------
# Terminal fixtures
# ---------------------------------------------------------------------------

SAMPLE_TERMINALS: list[dict[str, Any]] = [
    {
        "terminal_id": 7,
        "name": "Colman Dock",
        "lat": 47.6023,
        "lon": -122.3382,
        "radius_km": 2.0,
    },
    {
        "terminal_id": 3,
        "name": "Bainbridge Island Terminal",
        "lat": 47.6234,
        "lon": -122.5107,
        "radius_km": 3.0,
    },
    {
        "terminal_id": 4,
        "name": "Bremerton Terminal",
        "lat": 47.5617,
        "lon": -122.6245,
        "radius_km": 3.0,
    },
    {
        "terminal_id": 12,
        "name": "Kingston Terminal",
        "lat": 47.7948,
        "lon": -122.4945,
        "radius_km": 3.0,
    },
    {
        "terminal_id": 9,
        "name": "Edmonds Terminal",
        "lat": 47.8134,
        "lon": -122.3843,
        "radius_km": 3.0,
    },
    {
        "terminal_id": 10,
        "name": "Fauntleroy Terminal",
        "lat": 47.5231,
        "lon": -122.3932,
        "radius_km": 2.0,
    },
    {
        "terminal_id": 21,
        "name": "Vashon Island Terminal",
        "lat": 47.5082,
        "lon": -122.4638,
        "radius_km": 2.0,
    },
]


SAMPLE_COLLOQUIAL_NAMES: dict[str, dict[str, Any]] = {
    "seattle": {"terminal_name": "Colman Dock", "confidence": 1.0},
    "bainbridge": {"terminal_name": "Bainbridge Island Terminal", "confidence": 1.0},
    "bremerton": {"terminal_name": "Bremerton Terminal", "confidence": 1.0},
    "kingston": {"terminal_name": "Kingston Terminal", "confidence": 1.0},
    "edmonds": {"terminal_name": "Edmonds Terminal", "confidence": 1.0},
    "west seattle": {"terminal_name": "Fauntleroy Terminal", "confidence": 0.95},
    "vashon": {"terminal_name": "Vashon Island Terminal", "confidence": 1.0},
    "colman dock": {"terminal_name": "Colman Dock", "confidence": 1.0},
}


@pytest.fixture()
def sample_terminals() -> list[dict[str, Any]]:
    """Subset of WSF terminals for testing."""
    return SAMPLE_TERMINALS


@pytest.fixture()
def sample_colloquial_names() -> dict[str, dict[str, Any]]:
    """Subset of colloquial name mappings for testing."""
    return SAMPLE_COLLOQUIAL_NAMES


@pytest.fixture(autouse=True)
def _patch_config(sample_terminals, sample_colloquial_names):
    """Patch the config module caches directly to avoid S3 calls.

    Sets the module-level cache variables so get_terminals() and
    get_colloquial_names() return test data without triggering _load_from_s3().
    """
    import charon.config as config_mod

    original_terminals = config_mod._terminals_cache
    original_colloquial = config_mod._colloquial_cache

    config_mod._terminals_cache = sample_terminals
    config_mod._colloquial_cache = sample_colloquial_names

    yield

    config_mod._terminals_cache = original_terminals
    config_mod._colloquial_cache = original_colloquial


# ---------------------------------------------------------------------------
# Terminal model fixtures
# ---------------------------------------------------------------------------


@pytest.fixture()
def colman_dock() -> Terminal:
    return Terminal(terminal_id=7, name="Colman Dock", lat=47.6023, lon=-122.3382, radius_km=2.0)


@pytest.fixture()
def bainbridge() -> Terminal:
    return Terminal(
        terminal_id=3,
        name="Bainbridge Island Terminal",
        lat=47.6234,
        lon=-122.5107,
        radius_km=3.0,
    )


@pytest.fixture()
def bremerton() -> Terminal:
    return Terminal(
        terminal_id=4,
        name="Bremerton Terminal",
        lat=47.5617,
        lon=-122.6245,
        radius_km=3.0,
    )


# ---------------------------------------------------------------------------
# Departure fixtures
# ---------------------------------------------------------------------------


def make_departure(
    hour: int,
    minute: int = 0,
    *,
    status: DepartureStatus = DepartureStatus.ON_TIME,
    delay_minutes: int = 0,
    vessel: str = "M/V Tacoma",
    day_offset: int = 0,
) -> Departure:
    """Helper to create a Departure with a specific time today (or offset days)."""
    base = datetime.now(tz=UTC).replace(hour=hour, minute=minute, second=0, microsecond=0)
    dt = base + timedelta(days=day_offset)
    return Departure(
        departure_time=dt,
        vessel_name=vessel,
        status=status,
        delay_minutes=delay_minutes,
        departing_terminal_id=7,
        arriving_terminal_id=3,
    )


@pytest.fixture()
def three_departures_today() -> list[Departure]:
    """Three on-time departures remaining today."""
    return [
        make_departure(14, 15),
        make_departure(15, 0),
        make_departure(15, 45),
    ]


@pytest.fixture()
def five_departures_today() -> list[Departure]:
    """Five on-time departures remaining today (only first 3 should be read)."""
    return [
        make_departure(14, 15),
        make_departure(15, 0),
        make_departure(15, 45),
        make_departure(16, 30),
        make_departure(17, 15),
    ]


@pytest.fixture()
def one_departure_today() -> list[Departure]:
    """Single departure remaining today."""
    return [make_departure(23, 30)]


@pytest.fixture()
def tomorrow_departures() -> list[Departure]:
    """Three departures for tomorrow (next-day continuation)."""
    return [
        make_departure(6, 0, day_offset=1),
        make_departure(7, 30, day_offset=1),
        make_departure(9, 0, day_offset=1),
    ]


# ---------------------------------------------------------------------------
# DepartureResult fixtures
# ---------------------------------------------------------------------------


@pytest.fixture()
def departure_result_3_today(three_departures_today) -> DepartureResult:
    return DepartureResult(
        departures=three_departures_today,
        alerts=[],
        alerts_available=True,
    )


@pytest.fixture()
def departure_result_empty_today() -> DepartureResult:
    return DepartureResult(departures=[], alerts=[], alerts_available=True)


@pytest.fixture()
def departure_result_no_alerts(three_departures_today) -> DepartureResult:
    return DepartureResult(
        departures=three_departures_today,
        alerts=[],
        alerts_available=False,
    )


# ---------------------------------------------------------------------------
# Alert fixtures
# ---------------------------------------------------------------------------


@pytest.fixture()
def cancellation_alert() -> Alert:
    return Alert(
        bulletin_id="B-100",
        affected_routes=["1"],
        alert_type=AlertType.CANCELLATION,
        message="Sailing cancelled due to weather",
    )


@pytest.fixture()
def delay_alert() -> Alert:
    return Alert(
        bulletin_id="B-200",
        affected_routes=["1"],
        alert_type=AlertType.DELAY,
        message="Delayed 30 minutes due to mechanical issues",
    )


# ---------------------------------------------------------------------------
# Alexa request envelope fixtures
# ---------------------------------------------------------------------------


def build_alexa_request_envelope(
    *,
    lat: float | None = None,
    lon: float | None = None,
    intent_name: str | None = None,
    destination_slot: str | None = None,
    session_id: str = "amzn1.echo-api.session.test-123",
    session_attributes: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Build a mock Alexa request envelope dict."""
    context: dict[str, Any] = {"System": {}}
    if lat is not None and lon is not None:
        context["Geolocation"] = {
            "coordinate": {
                "latitudeInDegrees": lat,
                "longitudeInDegrees": lon,
            }
        }

    request: dict[str, Any] = {"type": "LaunchRequest"}
    if intent_name:
        request = {
            "type": "IntentRequest",
            "intent": {
                "name": intent_name,
                "slots": {},
            },
        }
        if destination_slot is not None:
            request["intent"]["slots"]["destination"] = {
                "name": "destination",
                "value": destination_slot,
            }

    return {
        "session": {
            "sessionId": session_id,
            "attributes": session_attributes or {},
        },
        "context": context,
        "request": request,
    }


@pytest.fixture()
def alexa_request_near_colman():
    """Alexa request with GPS near Colman Dock."""
    return build_alexa_request_envelope(lat=47.6025, lon=-122.3380)


@pytest.fixture()
def alexa_request_no_gps():
    """Alexa request with no Geolocation data."""
    return build_alexa_request_envelope()


@pytest.fixture()
def alexa_request_far_away():
    """Alexa request with GPS far from any terminal (Olympia area)."""
    return build_alexa_request_envelope(lat=47.0379, lon=-122.9007)


# ---------------------------------------------------------------------------
# WSF API response fixtures
# ---------------------------------------------------------------------------


def make_wsf_schedule_response(
    departures: list[dict[str, Any]] | None = None,
) -> list[dict[str, Any]]:
    """Build a mock WSF /scheduletoday response."""
    if departures is None:
        now = datetime.now(tz=UTC)
        departures = [
            {
                "DepartingTime": (
                    f"/Date({int((now + timedelta(hours=i)).timestamp() * 1000)}-0700)/"
                ),
                "VesselName": "M/V Tacoma",
                "DepartingTerminalID": 7,
                "ArrivingTerminalID": 3,
            }
            for i in range(1, 6)
        ]
    return [{"Times": departures}]


def make_wsf_alerts_response() -> list[dict[str, Any]]:
    """Build a mock WSF /alerts response."""
    return [
        {
            "BulletinID": 100,
            "BulletinText": "Sailing cancelled due to weather",
            "AlertType": "cancellation",
            "RouteInfo": [{"RouteID": 1}],
        },
        {
            "BulletinID": 200,
            "BulletinText": "Delayed 30 minutes",
            "AlertType": "delay",
            "RouteInfo": [{"RouteID": 2}],
        },
    ]


@pytest.fixture()
def wsf_schedule_response():
    return make_wsf_schedule_response()


@pytest.fixture()
def wsf_alerts_response():
    return make_wsf_alerts_response()
