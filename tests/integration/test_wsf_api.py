"""Integration tests: WSF API error scenarios with mocked responses.

Tests all HTTP error scenarios, timeout handling, and the partial success
contract (alert failure is non-fatal).

Test cases mapped to covenant test IDs:
    TC-WSF-2: API timeout triggers honest error
    TC-WSF-3: HTTP errors mapped correctly
    TC-WSF-5: Alert partial failure

Requirement traceability:
    FR-wsf_api.1, FR-wsf_api.3
    FR-error_handling.1, NFR-reliability.2
    US-3.1, US-3.4, US-7.1
"""

from __future__ import annotations

from unittest.mock import MagicMock, patch

import pytest
import urllib3

from charon.errors import ApiUnavailable, NoRouteFound
from charon.operators.wsf import WSFOperator
from tests.integration.conftest import (
    WSF_API_BASE,
    WSF_API_KEY,
    make_alerts_response_body,
    make_schedule_response_body,
)


@pytest.fixture()
def operator():
    return WSFOperator(api_base_url=WSF_API_BASE, api_access_code=WSF_API_KEY)


class TestHTTPErrorScenarios:
    """All HTTP error status codes mapped to correct Charon error types."""

    def test_http_400_raises_api_unavailable(self, operator):
        """HTTP 400 on schedule -> ApiUnavailable."""
        mock_resp = MagicMock(status=400)
        with (
            patch.object(operator._http, "request", return_value=mock_resp),
            pytest.raises(ApiUnavailable),
        ):
            operator.get_departures(7, 3)

    def test_http_401_raises_api_unavailable(self, operator):
        """HTTP 401 on schedule -> ApiUnavailable."""
        mock_resp = MagicMock(status=401)
        with (
            patch.object(operator._http, "request", return_value=mock_resp),
            pytest.raises(ApiUnavailable),
        ):
            operator.get_departures(7, 3)

    def test_http_403_raises_api_unavailable(self, operator):
        """HTTP 403 on schedule -> ApiUnavailable."""
        mock_resp = MagicMock(status=403)
        with (
            patch.object(operator._http, "request", return_value=mock_resp),
            pytest.raises(ApiUnavailable),
        ):
            operator.get_departures(7, 3)

    def test_http_404_raises_no_route_found(self, operator):
        """HTTP 404 on schedule -> NoRouteFound."""
        mock_resp = MagicMock(status=404)
        with (
            patch.object(operator._http, "request", return_value=mock_resp),
            pytest.raises(NoRouteFound),
        ):
            operator.get_departures(7, 3)

    def test_http_500_raises_api_unavailable(self, operator):
        """HTTP 500 on schedule -> ApiUnavailable."""
        mock_resp = MagicMock(status=500)
        with (
            patch.object(operator._http, "request", return_value=mock_resp),
            pytest.raises(ApiUnavailable),
        ):
            operator.get_departures(7, 3)


class TestTimeoutScenario:
    """TC-WSF-2: Timeout triggers ApiUnavailable error."""

    def test_schedule_timeout(self, operator):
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

    def test_schedule_http_error(self, operator):
        """Generic HTTP error on schedule raises ApiUnavailable."""
        with (
            patch.object(
                operator._http,
                "request",
                side_effect=urllib3.exceptions.HTTPError("connection failed"),
            ),
            pytest.raises(ApiUnavailable, match="HTTP error"),
        ):
            operator.get_departures(7, 3)


class TestAlertPartialFailure:
    """TC-WSF-5: Alert failure is non-fatal — departures proceed."""

    def test_alert_timeout_partial_success(self, operator):
        """Alert endpoint timeout: departures succeed, alerts absent."""
        mock_schedule = MagicMock()
        mock_schedule.status = 200
        mock_schedule.data = make_schedule_response_body(3).encode()

        with (
            patch.object(operator._http, "request", return_value=mock_schedule),
            patch("urllib3.PoolManager") as mock_pm,
        ):
            mock_alert_http = MagicMock()
            mock_alert_http.request.side_effect = urllib3.exceptions.TimeoutError()
            mock_pm.return_value = mock_alert_http

            result = operator.get_departures(7, 3)

        assert len(result.departures) == 3
        assert result.alerts_available is False

    def test_alert_http_400_partial_success(self, operator):
        """Alert endpoint HTTP 400: departures succeed, alerts absent."""
        mock_schedule = MagicMock()
        mock_schedule.status = 200
        mock_schedule.data = make_schedule_response_body(3).encode()

        mock_alerts = MagicMock()
        mock_alerts.status = 400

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

    def test_alert_http_500_partial_success(self, operator):
        """Alert endpoint HTTP 500: departures succeed, alerts absent."""
        mock_schedule = MagicMock()
        mock_schedule.status = 200
        mock_schedule.data = make_schedule_response_body(2).encode()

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

        assert len(result.departures) == 2
        assert result.alerts_available is False

    def test_both_schedule_and_alerts_succeed(self, operator):
        """Both endpoints succeed: full result with alerts."""
        mock_schedule = MagicMock()
        mock_schedule.status = 200
        mock_schedule.data = make_schedule_response_body(4).encode()

        mock_alerts = MagicMock()
        mock_alerts.status = 200
        mock_alerts.data = make_alerts_response_body().encode()

        with (
            patch.object(operator._http, "request", return_value=mock_schedule),
            patch("urllib3.PoolManager") as mock_pm,
        ):
            mock_alert_http = MagicMock()
            mock_alert_http.request.return_value = mock_alerts
            mock_pm.return_value = mock_alert_http

            result = operator.get_departures(7, 3)

        assert len(result.departures) == 4
        assert result.alerts_available is True
        assert len(result.alerts) >= 1


class TestNextDayContinuation:
    """Next-day schedule fetch when 0 departures remain today."""

    def test_next_day_fetch_success(self, operator):
        """Fetch tomorrow's departures when none remain today."""
        mock_response = MagicMock()
        mock_response.status = 200
        mock_response.data = make_schedule_response_body(3).encode()

        with patch.object(operator._http, "request", return_value=mock_response):
            deps = operator.get_departures_for_date("2026-03-03", 7, 3)

        assert len(deps) == 3

    def test_next_day_fetch_404(self, operator):
        """Next-day 404 raises NoRouteFound."""
        mock_response = MagicMock(status=404)
        with (
            patch.object(operator._http, "request", return_value=mock_response),
            pytest.raises(NoRouteFound),
        ):
            operator.get_departures_for_date("2026-03-03", 7, 3)

    def test_next_day_fetch_timeout(self, operator):
        """Next-day timeout raises ApiUnavailable."""
        with (
            patch.object(
                operator._http,
                "request",
                side_effect=urllib3.exceptions.TimeoutError(),
            ),
            pytest.raises(ApiUnavailable),
        ):
            operator.get_departures_for_date("2026-03-03", 7, 3)


class TestErrorMessageContent:
    """Verify error messages are honest and actionable."""

    def test_api_unavailable_message_is_honest(self):
        """ApiUnavailable produces honest message with no fabricated data."""
        error = ApiUnavailable("test reason")
        msg = error.spoken_message()
        assert "unavailable" in msg.lower()
        assert "fabricat" not in msg.lower()

    def test_no_route_message_names_terminals(self):
        """NoRouteFound names both origin and destination."""
        error = NoRouteFound("Colman Dock", "Bremerton Terminal")
        msg = error.spoken_message()
        assert "Colman Dock" in msg
        assert "Bremerton Terminal" in msg
