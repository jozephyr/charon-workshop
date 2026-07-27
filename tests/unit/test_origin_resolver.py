"""Unit tests for OriginResolver.

Test cases mapped to covenant test IDs:
    TC-ORIGIN-1: GPS within radius resolves to nearest terminal
    TC-ORIGIN-2: GPS outside all radii triggers explicit prompt
    TC-ORIGIN-3: Multiple terminals within radius selects nearest
    TC-ORIGIN-4: No GPS available triggers prompt
    TC-PRIVACY-1: GPS not persisted after resolution

Requirement traceability:
    FR-origin.1, FR-origin.2, FR-origin.3
    NFR-privacy.1, SEC-PRIV-001
    US-1.1, US-1.2, US-1.3, US-9.1
"""

from __future__ import annotations

import pytest

from charon.resolvers.origin import OriginResolver, _extract_geolocation
from tests.conftest import build_alexa_request_envelope


class TestResolveFromRequest:
    """Tests for GPS-based origin resolution via Alexa request context."""

    def test_gps_within_radius_resolves_terminal(self):
        """TC-ORIGIN-1: GPS near Colman Dock resolves correctly."""
        envelope = build_alexa_request_envelope(lat=47.6025, lon=-122.3380)
        resolver = OriginResolver()

        result = resolver.resolve_from_request(envelope)

        assert result.resolved is True
        assert result.terminal is not None
        assert result.terminal.name == "Colman Dock"
        assert result.terminal.terminal_id == 7
        assert result.prompt_needed is False

    def test_gps_outside_all_radii_triggers_prompt(self):
        """TC-ORIGIN-2: GPS far from any terminal triggers prompt."""
        envelope = build_alexa_request_envelope(lat=47.0379, lon=-122.9007)
        resolver = OriginResolver()

        result = resolver.resolve_from_request(envelope)

        assert result.resolved is False
        assert result.terminal is None
        assert result.prompt_needed is True

    def test_no_gps_available_triggers_prompt(self):
        """TC-ORIGIN-4: No Geolocation interface triggers prompt (stationary Echo)."""
        envelope = build_alexa_request_envelope()
        resolver = OriginResolver()

        result = resolver.resolve_from_request(envelope)

        assert result.resolved is False
        assert result.terminal is None
        assert result.prompt_needed is True

    def test_multiple_terminals_in_range_nearest_wins(self):
        """TC-ORIGIN-3: When multiple terminals overlap, nearest by distance wins.

        Place GPS between Vashon and Fauntleroy — both have 2km radius.
        GPS closer to Fauntleroy should resolve to Fauntleroy.
        """
        envelope = build_alexa_request_envelope(lat=47.5220, lon=-122.3940)
        resolver = OriginResolver()

        result = resolver.resolve_from_request(envelope)

        assert result.resolved is True
        assert result.terminal is not None
        assert result.terminal.name == "Fauntleroy Terminal"

    def test_gps_at_terminal_exact_location(self):
        """GPS at exact terminal coordinates resolves to that terminal."""
        envelope = build_alexa_request_envelope(lat=47.6234, lon=-122.5107)
        resolver = OriginResolver()

        result = resolver.resolve_from_request(envelope)

        assert result.resolved is True
        assert result.terminal is not None
        assert result.terminal.name == "Bainbridge Island Terminal"

    def test_empty_geolocation_object(self):
        """Empty Geolocation dict is treated as no GPS."""
        envelope = {"context": {"Geolocation": {}}, "request": {"type": "LaunchRequest"}}
        resolver = OriginResolver()

        result = resolver.resolve_from_request(envelope)

        assert result.resolved is False
        assert result.prompt_needed is True

    def test_malformed_geolocation_gracefully_handled(self):
        """Malformed coordinate data does not crash — falls through to prompt."""
        envelope = {
            "context": {"Geolocation": {"coordinate": {"latitudeInDegrees": "not_a_number"}}},
            "request": {"type": "LaunchRequest"},
        }
        resolver = OriginResolver()

        result = resolver.resolve_from_request(envelope)

        assert result.resolved is False
        assert result.prompt_needed is True


class TestResolveFromName:
    """Tests for spoken-name origin resolution (explicit prompt path)."""

    def test_exact_name_match(self):
        """Exact official terminal name resolves."""
        resolver = OriginResolver()
        result = resolver.resolve_from_name("Colman Dock")

        assert result.resolved is True
        assert result.terminal is not None
        assert result.terminal.name == "Colman Dock"
        assert result.terminal.terminal_id == 7

    def test_case_insensitive_match(self):
        """Name matching is case-insensitive."""
        resolver = OriginResolver()
        result = resolver.resolve_from_name("colman dock")

        assert result.resolved is True
        assert result.terminal is not None
        assert result.terminal.name == "Colman Dock"

    def test_no_match_returns_unresolved(self):
        """Unknown terminal name returns unresolved without prompt."""
        resolver = OriginResolver()
        result = resolver.resolve_from_name("Olympia")

        assert result.resolved is False
        assert result.terminal is None
        assert result.prompt_needed is False

    def test_whitespace_trimmed(self):
        """Leading/trailing whitespace is stripped before matching."""
        resolver = OriginResolver()
        result = resolver.resolve_from_name("  Bremerton Terminal  ")

        assert result.resolved is True
        assert result.terminal is not None
        assert result.terminal.name == "Bremerton Terminal"


class TestGpsPrivacy:
    """TC-PRIVACY-1: GPS coordinates not persisted after resolution."""

    def test_gps_not_stored_on_instance(self):
        """GPS coordinates must not be stored as instance attributes."""
        resolver = OriginResolver()
        envelope = build_alexa_request_envelope(lat=47.6025, lon=-122.3380)

        resolver.resolve_from_request(envelope)

        instance_vars = vars(resolver)
        for key, value in instance_vars.items():
            assert not isinstance(value, float), (
                f"Float value found on resolver instance: {key}={value}"
            )

    def test_gps_not_in_result(self):
        """Resolved OriginResult does not carry GPS coordinates."""
        resolver = OriginResolver()
        envelope = build_alexa_request_envelope(lat=47.6025, lon=-122.3380)

        result = resolver.resolve_from_request(envelope)

        result_vars = vars(result)
        for key in result_vars:
            assert key not in ("lat", "lon", "latitude", "longitude", "gps", "coords")


class TestExtractGeolocation:
    """Tests for the _extract_geolocation helper."""

    def test_valid_geolocation(self):
        envelope = build_alexa_request_envelope(lat=47.6, lon=-122.3)
        coords = _extract_geolocation(envelope)
        assert coords is not None
        assert coords == pytest.approx((47.6, -122.3))

    def test_missing_context(self):
        assert _extract_geolocation({}) is None

    def test_none_coordinates(self):
        envelope = {
            "context": {
                "Geolocation": {
                    "coordinate": {
                        "latitudeInDegrees": None,
                        "longitudeInDegrees": None,
                    }
                }
            }
        }
        assert _extract_geolocation(envelope) is None
