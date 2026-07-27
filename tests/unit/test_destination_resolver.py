"""Unit tests for DestinationResolver.

Test cases mapped to covenant test IDs:
    TC-DEST-1: High-confidence fuzzy match resolves silently
    TC-DEST-2: Low-confidence match returns named error
    TC-DEST-3: All colloquial names in mapping resolve correctly
    TC-DEST-4: Empty/missing destination handled gracefully

Requirement traceability:
    FR-destination.1, FR-destination.2, FR-destination.3
    SEC-INPUT-002
    US-2.1, US-2.2, US-2.3
"""

from __future__ import annotations

import pytest

from charon.errors import DestinationUnresolvable
from charon.resolvers.destination import DestinationResolver


class TestExactLookup:
    """Tier 1: exact dictionary lookup from colloquial-names.json."""

    def test_exact_colloquial_match(self):
        """TC-DEST-1: Exact colloquial key resolves silently."""
        resolver = DestinationResolver()
        result = resolver.resolve("seattle")

        assert result.terminal_name == "Colman Dock"
        assert result.terminal_id == 7
        assert result.confidence == 100.0
        assert result.match_source == "exact"

    def test_exact_match_case_insensitive(self):
        """Case-insensitive exact lookup."""
        resolver = DestinationResolver()
        result = resolver.resolve("Seattle")

        assert result.terminal_name == "Colman Dock"
        assert result.match_source == "exact"

    def test_exact_match_with_whitespace(self):
        """Leading/trailing whitespace stripped before lookup."""
        resolver = DestinationResolver()
        result = resolver.resolve("  bainbridge  ")

        assert result.terminal_name == "Bainbridge Island Terminal"
        assert result.terminal_id == 3

    def test_resolved_name_maps_to_correct_terminal_id(self):
        """Resolved terminal name maps to the correct WSF API terminal_id."""
        resolver = DestinationResolver()

        result = resolver.resolve("bremerton")
        assert result.terminal_id == 4
        assert result.terminal.terminal_id == 4

        result = resolver.resolve("kingston")
        assert result.terminal_id == 12
        assert result.terminal.terminal_id == 12


class TestFuzzyMatch:
    """Tier 2: rapidfuzz fallback matching."""

    def test_fuzzy_match_above_threshold(self):
        """Fuzzy match with score >= 85 resolves silently."""
        resolver = DestinationResolver(confidence_threshold=85)
        result = resolver.resolve("Bainbridge Island Terminal")

        assert result.terminal_name == "Bainbridge Island Terminal"
        assert result.confidence >= 85
        assert result.match_source in ("exact", "fuzzy")

    def test_fuzzy_match_below_threshold_raises(self):
        """TC-DEST-2: Fuzzy match below threshold raises DestinationUnresolvable."""
        resolver = DestinationResolver(confidence_threshold=85)

        with pytest.raises(DestinationUnresolvable) as exc_info:
            resolver.resolve("Port Orchard")

        assert "Port Orchard" in str(exc_info.value)

    def test_no_match_raises(self):
        """Completely unrecognized input raises DestinationUnresolvable."""
        resolver = DestinationResolver()

        with pytest.raises(DestinationUnresolvable) as exc_info:
            resolver.resolve("xyzzy")

        assert "xyzzy" in str(exc_info.value)

    def test_fuzzy_threshold_configurable(self):
        """Custom threshold gates resolution appropriately."""
        resolver_strict = DestinationResolver(confidence_threshold=99)

        with pytest.raises(DestinationUnresolvable):
            resolver_strict.resolve("seattl")


class TestEdgeCases:
    """Edge case handling for destination resolution."""

    def test_empty_string_raises(self):
        """TC-DEST-4: Empty destination slot raises DestinationUnresolvable."""
        resolver = DestinationResolver()

        with pytest.raises(DestinationUnresolvable):
            resolver.resolve("")

    def test_whitespace_only_raises(self):
        """Whitespace-only input raises DestinationUnresolvable."""
        resolver = DestinationResolver()

        with pytest.raises(DestinationUnresolvable):
            resolver.resolve("   ")

    def test_none_input_raises(self):
        """None input raises DestinationUnresolvable."""
        resolver = DestinationResolver()

        with pytest.raises(DestinationUnresolvable):
            resolver.resolve(None)  # type: ignore[arg-type]


class TestAllColloquialMappings:
    """TC-DEST-3: Verify all colloquial entries resolve correctly."""

    def test_all_colloquial_names_resolve(self, sample_colloquial_names):
        """Every entry in the colloquial mapping produces a resolution."""
        resolver = DestinationResolver()

        for colloquial_key, entry in sample_colloquial_names.items():
            result = resolver.resolve(colloquial_key)
            assert result.terminal_name == entry["terminal_name"], (
                f"Colloquial '{colloquial_key}' resolved to "
                f"'{result.terminal_name}', expected '{entry['terminal_name']}'"
            )


class TestDestinationResultStructure:
    """Verify DestinationResult carries all expected fields."""

    def test_result_has_terminal_object(self):
        """Result includes a full Terminal model object."""
        resolver = DestinationResolver()
        result = resolver.resolve("seattle")

        assert result.terminal is not None
        assert result.terminal.terminal_id == 7
        assert result.terminal.name == "Colman Dock"
        assert result.terminal.lat == pytest.approx(47.6023)
        assert result.terminal.lon == pytest.approx(-122.3382)
