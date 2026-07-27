"""Integration test fixtures — mocked WSF API via responses library.

Provides pre-configured WSF API mock fixtures that simulate the full
HTTP request/response cycle for integration tests.
"""

from __future__ import annotations

import json
from datetime import UTC, datetime, timedelta
from unittest.mock import patch

import pytest

# WSF API base URL used in tests
WSF_API_BASE = "https://www.wsdot.wa.gov/ferries/api"
WSF_API_KEY = "test-key"


def make_schedule_response_body(count: int = 5) -> str:
    """Build a JSON string matching WSF /scheduletoday response."""
    now = datetime.now(tz=UTC)
    times = []
    for i in range(count):
        ts = now + timedelta(hours=i + 1)
        ms = int(ts.timestamp() * 1000)
        times.append(
            {
                "DepartingTime": f"/Date({ms}-0700)/",
                "VesselName": f"M/V Vessel{i}",
                "DepartingTerminalID": 7,
                "ArrivingTerminalID": 3,
            }
        )
    return json.dumps([{"Times": times}])


def make_alerts_response_body() -> str:
    """Build a JSON string matching WSF /alerts response."""
    return json.dumps(
        [
            {
                "BulletinID": 100,
                "BulletinText": "Cancelled due to weather",
                "AlertType": "cancellation",
                "RouteInfo": [{"RouteID": 1}],
            }
        ]
    )


def make_empty_schedule_response() -> str:
    """WSF schedule response with no remaining departures."""
    return json.dumps([{"Times": []}])


@pytest.fixture()
def wsf_env_vars():
    """Set WSF API environment variables for handler tests."""
    with patch.dict(
        "os.environ",
        {
            "WSF_API_BASE_URL": WSF_API_BASE,
            "WSF_API_KEY": WSF_API_KEY,
            "CONFIG_BUCKET": "test-bucket",
            "ENVIRONMENT": "test",
        },
    ):
        yield
