"""Unit tests for WSFOperator.

Test cases mapped to covenant test IDs:
    TC-WSF-1: Successful fetch returns valid departure data
    TC-WSF-2: API timeout triggers ApiUnavailable
    TC-WSF-3: HTTP errors mapped to correct error types
    TC-WSF-5: Alert fetch failure is non-fatal (partial success)

Requirement traceability:
    FR-wsf_api.1, FR-wsf_api.2, FR-wsf_api.3
    FR-error_handling.1
    NFR-performance.2, NFR-accuracy.1
    US-3.1, US-3.2, US-3.3, US-3.4, US-7.1
"""

from __future__ import annotations

import json
from datetime import UTC, datetime, timedelta
from unittest.mock import MagicMock, patch

import pytest
import urllib3

from charon.errors import ApiUnavailable, NoRouteFound
from charon.operators.wsf import WSFOperator, _parse_wsf_datetime

BASE_URL = "https://www.wsdot.wa.gov/ferries/api"
ACCESS_CODE = "test-access-code"


@pytest.fixture()
def operator():
    return WSFOperator(api_base_url=BASE_URL, api_access_code=ACCESS_CODE)


def _make_schedule_json(count: int = 3) -> bytes:
    """Build a mock WSF schedule JSON response body."""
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
    return json.dumps([{"Times": times}]).encode()


def _make_alerts_json() -> bytes:
    """Build a mock WSF alerts JSON response body."""
    return json.dumps(
        [
            {
                "BulletinID": 100,
                "BulletinText": "Cancelled",
                "AlertType": "cancellation",
                "RouteInfo": [{"RouteID": 1}],
            }
        ]
    ).encode()


class TestSuccessfulFetch:
    """TC-WSF-1: Live fetch returns valid departure data."""

    def test_get_departures_success(self, operator):
        """Successful schedule + alerts fetch returns DepartureResult."""
        mock_schedule = MagicMock()
        mock_schedule.status = 200
        mock_schedule.data = _make_schedule_json(3)

        mock_alerts = MagicMock()
        mock_alerts.status = 200
        mock_alerts.data = _make_alerts_json()

        with (
            patch.object(operator._http, "request", return_value=mock_schedule),
            patch("urllib3.PoolManager") as mock_pm,
        ):
            mock_alert_http = MagicMock()
            mock_alert_http.request.return_value = mock_alerts
            mock_pm.return_value = mock_alert_http

            result = operator.get_departures(7, 3)

        assert len(result.departures) == 3
        assert result.alerts_available is True
        assert len(result.alerts) >= 1

    def test_departures_ordered_chronologically(self, operator):
        """Departures are sorted by departure_time."""
        mock_response = MagicMock()
        mock_response.status = 200
        mock_response.data = _make_schedule_json(5)

        mock_alerts = MagicMock()
        mock_alerts.status = 200
        mock_alerts.data = b"[]"

        with (
            patch.object(operator._http, "request", return_value=mock_response),
            patch("urllib3.PoolManager") as mock_pm,
        ):
            mock_alert_http = MagicMock()
            mock_alert_http.request.return_value = mock_alerts
            mock_pm.return_value = mock_alert_http

            result = operator.get_departures(7, 3)

        times = [d.departure_time for d in result.departures]
        assert times == sorted(times)


class TestTimeout:
    """TC-WSF-2: API timeout triggers ApiUnavailable."""

    def test_schedule_timeout_raises_api_unavailable(self, operator):
        """Schedule endpoint timeout raises ApiUnavailable."""
        with (
            patch.object(
                operator._http,
                "request",
                side_effect=urllib3.exceptions.TimeoutError(),
            ),
            pytest.raises(ApiUnavailable, match="timed out"),
        ):
            operator.get_departures(7, 3)

    def test_timeout_value_approximately_1500ms(self):
        """Operator is configured with ~1500ms timeout."""
        op = WSFOperator(api_base_url=BASE_URL, api_access_code=ACCESS_CODE)
        assert op._timeout == pytest.approx(1.5)


class TestHttpErrors:
    """TC-WSF-3: HTTP error status codes mapped correctly."""

    @pytest.mark.parametrize("status_code", [400, 401, 403, 500])
    def test_http_error_raises_api_unavailable(self, operator, status_code):
        """HTTP 400/401/403/500 on schedule endpoint raises ApiUnavailable."""
        mock_response = MagicMock()
        mock_response.status = status_code

        with (
            patch.object(operator._http, "request", return_value=mock_response),
            pytest.raises(ApiUnavailable),
        ):
            operator.get_departures(7, 3)

    def test_http_404_raises_no_route_found(self, operator):
        """HTTP 404 on schedule endpoint raises NoRouteFound."""
        mock_response = MagicMock()
        mock_response.status = 404

        with (
            patch.object(operator._http, "request", return_value=mock_response),
            pytest.raises(NoRouteFound),
        ):
            operator.get_departures(7, 3)

    def test_http_error_on_alert_is_nonfatal(self, operator):
        """HTTP error on /alerts does not fail the session."""
        mock_schedule = MagicMock()
        mock_schedule.status = 200
        mock_schedule.data = _make_schedule_json(3)

        mock_alerts = MagicMock()
        mock_alerts.status = 500

        with (
            patch.object(operator._http, "request", return_value=mock_schedule),
            patch("urllib3.PoolManager") as mock_pm,
        ):
            mock_alert_http = MagicMock()
            mock_alert_http.request.return_value = mock_alerts
            mock_pm.return_value = mock_alert_http

            result = operator.get_departures(7, 3)

        assert len(result.departures) == 3
        assert result.alerts_available is False


class TestPartialSuccess:
    """TC-WSF-5: Alert failure is non-fatal — partial success contract."""

    def test_alert_timeout_proceeds_without_alerts(self, operator):
        """Alert endpoint timeout: departures proceed, alerts_available=False."""
        mock_schedule = MagicMock()
        mock_schedule.status = 200
        mock_schedule.data = _make_schedule_json(2)

        with (
            patch.object(operator._http, "request", return_value=mock_schedule),
            patch("urllib3.PoolManager") as mock_pm,
        ):
            mock_alert_http = MagicMock()
            mock_alert_http.request.side_effect = urllib3.exceptions.TimeoutError()
            mock_pm.return_value = mock_alert_http

            result = operator.get_departures(7, 3)

        assert len(result.departures) == 2
        assert result.alerts_available is False
        assert result.alerts == []

    def test_alert_http_error_proceeds_without_alerts(self, operator):
        """Alert endpoint HTTP error: departures proceed, alerts_available=False."""
        mock_schedule = MagicMock()
        mock_schedule.status = 200
        mock_schedule.data = _make_schedule_json(3)

        mock_alerts = MagicMock()
        mock_alerts.status = 403

        with (
            patch.object(operator._http, "request", return_value=mock_schedule),
            patch("urllib3.PoolManager") as mock_pm,
        ):
            mock_alert_http = MagicMock()
            mock_alert_http.request.return_value = mock_alerts
            mock_pm.return_value = mock_alert_http

            result = operator.get_departures(7, 3)

        assert len(result.departures) == 3
        assert result.alerts_available is False


class TestGetDeparturesForDate:
    """Next-day continuation via /schedule/{date}."""

    def test_get_departures_for_date_success(self, operator):
        """Future date schedule fetch returns departures."""
        mock_response = MagicMock()
        mock_response.status = 200
        mock_response.data = _make_schedule_json(3)

        with patch.object(operator._http, "request", return_value=mock_response):
            deps = operator.get_departures_for_date("2026-03-03", 7, 3)

        assert len(deps) == 3


class TestParseDatetime:
    """WSF datetime string parsing."""

    def test_dotnet_date_format(self):
        """Parse /Date(...)/ format used by WSF API."""
        dt = _parse_wsf_datetime("/Date(1709312400000-0700)/")
        assert dt is not None
        assert isinstance(dt, datetime)

    def test_iso_format(self):
        """Parse ISO 8601 format."""
        dt = _parse_wsf_datetime("2026-03-01T14:00:00+00:00")
        assert dt is not None
        assert dt.hour == 14

    def test_empty_string(self):
        assert _parse_wsf_datetime("") is None

    def test_none_returns_none(self):
        assert _parse_wsf_datetime(None) is None  # type: ignore[arg-type]

    def test_invalid_string(self):
        assert _parse_wsf_datetime("not-a-date") is None


class TestServiceAlerts:
    """Service alerts fetch and parse."""

    def test_get_service_alerts_success(self, operator):
        """Successful alert fetch returns parsed Alert objects."""
        mock_response = MagicMock()
        mock_response.status = 200
        mock_response.data = _make_alerts_json()

        with patch("urllib3.PoolManager") as mock_pm:
            mock_alert_http = MagicMock()
            mock_alert_http.request.return_value = mock_response
            mock_pm.return_value = mock_alert_http

            alerts = operator.get_service_alerts()

        assert alerts is not None
        assert len(alerts) == 1
        assert alerts[0].alert_type.value == "cancellation"

    def test_get_service_alerts_failure_returns_none(self, operator):
        """Alert fetch failure returns None (not empty list)."""
        with patch("urllib3.PoolManager") as mock_pm:
            mock_alert_http = MagicMock()
            mock_alert_http.request.side_effect = urllib3.exceptions.TimeoutError()
            mock_pm.return_value = mock_alert_http

            alerts = operator.get_service_alerts()

        assert alerts is None
