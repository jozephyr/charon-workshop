"""OriginResolver — infer departure terminal from device GPS.

Extracts Geolocation coordinates from the Alexa request context and resolves
the nearest WSF terminal within its configured proximity radius. When GPS is
unavailable or no terminal is within range, signals that an explicit origin
prompt is needed.

GPS coordinates are function-local only — never persisted, never logged
(SEC-PRIV-001, NFR-privacy.1).

Requirement traceability:
    FR-origin.1 (infer from GPS, state name aloud)
    FR-origin.2 (prompt when not near terminal)
    FR-origin.3 (per-terminal proximity radius)
    NFR-privacy.1 (GPS transient-only)
    SEC-PRIV-001 (never persisted, never logged)
    US-1.1, US-1.2, US-1.3
"""

from __future__ import annotations

import logging
from dataclasses import dataclass
from typing import Any

from haversine import Unit, haversine

from charon.config import get_terminals
from charon.models import Terminal

logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class OriginResult:
    """Result of origin terminal resolution.

    Attributes:
        resolved: Whether a terminal was successfully resolved.
        terminal: The resolved Terminal, or None if prompt needed.
        prompt_needed: Whether the user should be prompted for origin.
    """

    resolved: bool
    terminal: Terminal | None = None
    prompt_needed: bool = False


class OriginResolver:
    """Resolves the user's origin terminal from device GPS location.

    Loads terminal proximity data from the S3-backed config cache. Computes
    haversine distance from device coordinates to each terminal and selects
    the nearest one within its configured radius.

    GPS coordinates exist only as function-local parameters — they are never
    stored as instance attributes, class variables, or logged.
    """

    def resolve_from_request(self, request_envelope: dict[str, Any]) -> OriginResult:
        """Attempt to resolve origin from Alexa request context.

        Extracts GPS from the Geolocation interface if available.
        GPS values are function-local only.

        Args:
            request_envelope: The full Alexa request envelope.

        Returns:
            OriginResult indicating resolution success or prompt needed.
        """
        coords = _extract_geolocation(request_envelope)
        if coords is None:
            logger.info("No geolocation data available; origin prompt needed")
            return OriginResult(resolved=False, prompt_needed=True)

        lat, lon = coords
        return self._resolve_nearest(lat, lon)

    def resolve_from_name(self, spoken_name: str) -> OriginResult:
        """Resolve origin from a user-spoken terminal name.

        Used when the user was prompted for their origin and responds
        with a terminal name.

        Args:
            spoken_name: The user's spoken terminal name.

        Returns:
            OriginResult with the matched terminal or unresolved.
        """
        terminals = get_terminals()
        name_lower = spoken_name.lower().strip()

        for t in terminals:
            if t["name"].lower() == name_lower:
                terminal = _dict_to_terminal(t)
                return OriginResult(resolved=True, terminal=terminal)

        return OriginResult(resolved=False, prompt_needed=False)

    def _resolve_nearest(self, lat: float, lon: float) -> OriginResult:
        """Find the nearest terminal within radius using haversine distance.

        GPS coordinates (lat, lon) exist only as local parameters and are
        discarded when this method returns.

        Args:
            lat: Device latitude in decimal degrees.
            lon: Device longitude in decimal degrees.

        Returns:
            OriginResult with nearest terminal if within radius.
        """
        terminals = get_terminals()
        device_coords = (lat, lon)

        nearest: Terminal | None = None
        nearest_distance = float("inf")

        for t in terminals:
            terminal_coords = (t["lat"], t["lon"])
            distance_km = haversine(device_coords, terminal_coords, unit=Unit.KILOMETERS)
            radius_km = t.get("radius_km", 3.0)

            if distance_km <= radius_km and distance_km < nearest_distance:
                nearest_distance = distance_km
                nearest = _dict_to_terminal(t)

        if nearest is not None:
            logger.info("Origin resolved to: %s", nearest.name)
            return OriginResult(resolved=True, terminal=nearest)

        logger.info("No terminal within radius; origin prompt needed")
        return OriginResult(resolved=False, prompt_needed=True)


def _extract_geolocation(request_envelope: dict[str, Any]) -> tuple[float, float] | None:
    """Extract GPS coordinates from the Alexa Geolocation interface.

    The Geolocation interface is available on mobile devices and Echo Auto.
    Stationary Echo devices do not provide real-time GPS.

    Coordinates are returned as a tuple and never stored beyond the caller's
    local scope.

    Args:
        request_envelope: The full Alexa request envelope.

    Returns:
        (latitude, longitude) tuple if available, None otherwise.
    """
    try:
        context = request_envelope.get("context", {})
        geolocation = context.get("Geolocation", {})
        if not geolocation:
            return None

        coordinate = geolocation.get("coordinate", {})
        lat = coordinate.get("latitudeInDegrees")
        lon = coordinate.get("longitudeInDegrees")

        if lat is not None and lon is not None:
            return (float(lat), float(lon))
    except (TypeError, ValueError, KeyError):
        pass

    return None


def _dict_to_terminal(t: dict[str, Any]) -> Terminal:
    """Convert a terminal config dict to a Terminal model."""
    return Terminal(
        terminal_id=t["terminal_id"],
        name=t["name"],
        lat=t["lat"],
        lon=t["lon"],
        radius_km=t.get("radius_km", 3.0),
    )
