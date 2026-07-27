"""Internal data models for Charon, aligned with WSF API response schemas.

These models represent Charon's internal view of WSF data after parsing API
responses. They decouple Charon's business logic from the raw WSF API JSON
structure, allowing the WSFOperator to translate API responses into these
canonical types.

API covenant schemas mapped:
    DepartureObject → Departure (single sailing)
    TerminalObject  → Terminal (WSF terminal with location)
    BulletinObject  → Alert (service alert/bulletin)

Composite types:
    DepartureResult → Aggregation returned by FerryOperator.get_departures()

Requirement traceability:
    FR-wsf_api.1, FR-wsf_api.2, FR-wsf_api.3
    FR-departure_readout.1-4, FR-alerts.1-3
    US-3.1, US-3.2, US-3.3, US-4.1-4.4, US-5.1-5.3
"""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from datetime import datetime


class DepartureStatus(Enum):
    """Status of a scheduled departure reflecting real-time alerts.

    Maps to the API covenant's DepartureObject.status enum:
    on_time, delayed, cancelled.
    """

    ON_TIME = "on_time"
    DELAYED = "delayed"
    CANCELLED = "cancelled"


class AlertType(Enum):
    """Classification of a WSF service alert.

    Maps to the API covenant's BulletinObject.alert_type enum:
    cancellation, delay, schedule_change, general.
    """

    CANCELLATION = "cancellation"
    DELAY = "delay"
    SCHEDULE_CHANGE = "schedule_change"
    GENERAL = "general"


@dataclass(frozen=True)
class Terminal:
    """A WSF terminal with identifier, name, and geographic location.

    Maps to the API covenant's TerminalObject. The terminal_id is the WSF API's
    numeric identifier used in API calls. The name is the official WSF terminal
    name used in spoken output.

    Attributes:
        terminal_id: WSF API numeric terminal identifier.
        name: Official WSF terminal name (e.g., "Colman Dock").
        lat: Latitude in decimal degrees.
        lon: Longitude in decimal degrees.
        radius_km: Proximity radius for GPS-based origin resolution.
    """

    terminal_id: int
    name: str
    lat: float
    lon: float
    radius_km: float = 3.0


@dataclass(frozen=True)
class Departure:
    """A single scheduled departure from the WSF Schedule API.

    Maps to the API covenant's DepartureObject. The departure_time is parsed
    from the WSF API's date-time string into a Python datetime for formatting.

    Attributes:
        departure_time: Scheduled departure time.
        vessel_name: Name of the vessel operating this departure.
        status: Current departure status (on_time, delayed, cancelled).
        delay_minutes: Delay duration in minutes; only meaningful when status is DELAYED.
        departing_terminal_id: WSF terminal ID of the departure terminal.
        arriving_terminal_id: WSF terminal ID of the arrival terminal.
    """

    departure_time: datetime
    vessel_name: str
    status: DepartureStatus = DepartureStatus.ON_TIME
    delay_minutes: int = 0
    departing_terminal_id: int = 0
    arriving_terminal_id: int = 0


@dataclass(frozen=True)
class Alert:
    """A service alert bulletin from the WSF Bulletins/Alerts API.

    Maps to the API covenant's BulletinObject. Alerts are fetched globally and
    filtered by route on the client side.

    Attributes:
        bulletin_id: Unique bulletin identifier from WSF.
        affected_routes: Route identifiers affected by this alert.
        alert_type: Classification of the service alert.
        message: Human-readable alert message text.
    """

    bulletin_id: str
    affected_routes: list[str]
    alert_type: AlertType
    message: str


@dataclass
class DepartureResult:
    """Aggregation of departure and alert data returned by FerryOperator.get_departures().

    This is the composite result type that the WSFOperator returns after
    fetching from the schedule and alerts endpoints. It carries both the
    departure list and any applicable alerts, supporting the partial success
    contract (alerts may be absent if the alerts endpoint failed).

    Attributes:
        departures: List of upcoming departures, ordered by departure_time.
        alerts: List of active alerts for the route. Empty if alerts fetch failed.
        origin_terminal: Resolved origin terminal name.
        destination_terminal: Resolved destination terminal name.
        alerts_available: Whether alerts were successfully fetched. False means
            the alerts endpoint failed and departures proceed without status.
    """

    departures: list[Departure] = field(default_factory=list)
    alerts: list[Alert] = field(default_factory=list)
    origin_terminal: str = ""
    destination_terminal: str = ""
    alerts_available: bool = True
