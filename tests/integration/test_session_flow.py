"""Integration tests: full session flow with mocked WSF API.

Tests the complete path from Alexa request to spoken response, verifying
the canonical flow (origin -> destination -> readout -> session end) with
mocked WSF API responses via the `responses` library.

Test cases mapped to covenant test IDs:
    TC-SESSION-1: Session ends with shouldEndSession=true
    TC-SESSION-2: Canonical flow order enforced
    TC-WSF-4: Service alerts fetched alongside departures
    TC-ERROR-2: Zero silent failures

Requirement traceability:
    FR-session.1, FR-session.2, FR-session.3
    FR-wsf_api.1, FR-wsf_api.3
    FR-error_handling.2
    US-3.1, US-6.1, US-6.2, US-6.3, US-7.2
"""

from __future__ import annotations

from unittest.mock import MagicMock, patch

from charon.errors import (
    ApiUnavailable,
    DestinationUnresolvable,
    NoRouteFound,
    OriginUnresolvable,
    UnexpectedError,
)
from charon.models import DepartureResult, DepartureStatus
from charon.operators.wsf import WSFOperator
from charon.readout import build_readout
from charon.resolvers.destination import DestinationResolver
from charon.resolvers.origin import OriginResolver
from charon.session import SessionController, SessionPhase
from tests.conftest import build_alexa_request_envelope, make_departure
from tests.integration.conftest import (
    WSF_API_BASE,
    WSF_API_KEY,
    make_alerts_response_body,
    make_schedule_response_body,
)


class TestCanonicalSessionFlow:
    """Full canonical session flow: origin -> destination -> readout -> end."""

    def test_gps_origin_with_destination_produces_readout(self):
        """Complete flow: GPS origin + spoken destination -> readout -> session end."""
        resolver_origin = OriginResolver()
        envelope = build_alexa_request_envelope(lat=47.6025, lon=-122.3380)
        origin = resolver_origin.resolve_from_request(envelope)

        assert origin.resolved is True
        assert origin.terminal.name == "Colman Dock"

        resolver_dest = DestinationResolver()
        dest = resolver_dest.resolve("bainbridge")

        assert dest.terminal_name == "Bainbridge Island Terminal"

        mock_schedule = MagicMock()
        mock_schedule.status = 200
        mock_schedule.data = make_schedule_response_body(3).encode()

        mock_alerts = MagicMock()
        mock_alerts.status = 200
        mock_alerts.data = make_alerts_response_body().encode()

        operator = WSFOperator(WSF_API_BASE, WSF_API_KEY)

        with (
            patch.object(operator._http, "request", return_value=mock_schedule),
            patch("urllib3.PoolManager") as mock_pm,
        ):
            mock_alert_http = MagicMock()
            mock_alert_http.request.return_value = mock_alerts
            mock_pm.return_value = mock_alert_http

            result = operator.get_departures(
                origin.terminal.terminal_id,
                dest.terminal_id,
            )

        assert len(result.departures) > 0
        assert result.alerts_available is True

        readout = build_readout(dest.terminal_name, result)

        assert readout.startswith("Heading to Bainbridge Island Terminal.")
        assert "Next ferries are" in readout

        controller = SessionController()
        controller.advance_to_destination()
        controller.advance_to_readout()
        response = controller.deliver_readout(readout)

        assert response.should_end_session is True
        assert controller.is_ended() is True

    def test_prompted_origin_flow(self):
        """Flow when GPS is unavailable: prompt -> spoken origin -> destination -> readout."""
        resolver_origin = OriginResolver()
        envelope = build_alexa_request_envelope()
        origin = resolver_origin.resolve_from_request(envelope)

        assert origin.resolved is False
        assert origin.prompt_needed is True

        controller = SessionController()
        prompt_response = controller.prompt_for_origin()
        assert prompt_response.should_end_session is False

        origin_name = resolver_origin.resolve_from_name("Colman Dock")
        assert origin_name.resolved is True

        resolver_dest = DestinationResolver()
        dest = resolver_dest.resolve("bremerton")
        assert dest.terminal_name == "Bremerton Terminal"


class TestSessionLifecycleIntegration:
    """Session lifecycle behaviors across components."""

    def test_session_controller_phases_during_flow(self):
        """Phase transitions match canonical order during full flow."""
        controller = SessionController()
        phases: list[SessionPhase] = [controller.phase]

        controller.prompt_for_destination()
        phases.append(controller.phase)

        controller.advance_to_readout()
        phases.append(controller.phase)

        controller.deliver_readout("test")
        phases.append(controller.phase)

        assert phases == [
            SessionPhase.ORIGIN,
            SessionPhase.DESTINATION,
            SessionPhase.READOUT,
            SessionPhase.END,
        ]

    def test_error_at_destination_ends_session(self):
        """DestinationUnresolvable at destination phase ends session."""
        controller = SessionController()
        controller.advance_to_destination()

        try:
            resolver = DestinationResolver()
            resolver.resolve("xyzzy_invalid")
        except DestinationUnresolvable as e:
            response = controller.deliver_error(e.spoken_message())

        assert response.should_end_session is True
        assert controller.is_ended() is True
        assert "xyzzy_invalid" in response.speech

    def test_error_at_api_fetch_ends_session(self):
        """ApiUnavailable during WSF fetch ends session."""
        controller = SessionController()
        controller.advance_to_destination()
        controller.advance_to_readout()

        error = ApiUnavailable("test timeout")
        response = controller.deliver_error(error.spoken_message())

        assert response.should_end_session is True
        assert "unavailable" in response.speech.lower()


class TestZeroSilentFailures:
    """TC-ERROR-2: Every error path produces a spoken response."""

    def test_all_error_types_produce_spoken_session_end(self):
        """All 5 error types produce spoken response + session end."""
        errors = [
            OriginUnresolvable("test_input"),
            DestinationUnresolvable("test_dest"),
            ApiUnavailable("timeout"),
            NoRouteFound("A", "B"),
            UnexpectedError("details"),
        ]

        for error in errors:
            controller = SessionController()
            response = controller.deliver_error(error.spoken_message())

            assert response.should_end_session is True, (
                f"{type(error).__name__} did not end session"
            )
            assert len(response.speech) > 0, f"{type(error).__name__} produced empty speech"
            assert controller.is_ended() is True


class TestAlertIntegration:
    """TC-WSF-4: Alerts integrated into departure readout."""

    def test_alerts_appear_in_readout_when_available(self):
        """When alerts mark departures as delayed, readout includes delay text."""
        deps = [
            make_departure(14, 15, status=DepartureStatus.DELAYED, delay_minutes=30),
            make_departure(15, 0),
            make_departure(15, 45),
        ]
        result = DepartureResult(departures=deps, alerts=[], alerts_available=True)
        readout = build_readout("Bremerton Terminal", result)

        assert "delayed 30 minutes" in readout
        assert "on time" in readout

    def test_alerts_unavailable_readout_proceeds(self):
        """When alerts are unavailable, readout omits status annotations."""
        deps = [make_departure(14, 15), make_departure(15, 0), make_departure(15, 45)]
        result = DepartureResult(departures=deps, alerts=[], alerts_available=False)
        readout = build_readout("Bremerton Terminal", result)

        assert "Heading to Bremerton Terminal." in readout
        assert "on time" not in readout
        assert "delayed" not in readout
