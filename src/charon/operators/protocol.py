"""FerryOperator Protocol interface for structural subtyping.

Defines the contract that any ferry operator implementation must satisfy.
WSFOperator is the sole v1 implementation. Future operators (e.g., BC Ferries)
can implement this protocol without inheriting from a base class.

Uses Python Protocol (PEP 544) for structural subtyping — no import coupling
between the protocol and its implementations.

Requirement traceability:
    NFR-extensibility.1, US-11.1
    FR-wsf_api.1, FR-wsf_api.2, FR-wsf_api.3
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Protocol

if TYPE_CHECKING:
    from charon.models import Alert, DepartureResult, Terminal


class FerryOperator(Protocol):
    """Protocol defining the interface for ferry operator integrations.

    Any class implementing these four methods satisfies the protocol via
    structural subtyping — no explicit inheritance required.
    """

    def get_departures(self, origin_id: int, destination_id: int) -> DepartureResult:
        """Fetch upcoming departures for a terminal pair.

        Args:
            origin_id: WSF numeric terminal ID for the departure terminal.
            destination_id: WSF numeric terminal ID for the arrival terminal.

        Returns:
            DepartureResult containing ordered departures and any alerts.

        Raises:
            ApiUnavailable: On HTTP error or timeout.
            NoRouteFound: When no valid route exists between terminals.
        """
        ...

    def get_service_alerts(self) -> list[Alert]:
        """Fetch currently active service alerts.

        Returns:
            List of active Alert objects. Empty list if alerts endpoint fails
            (partial success contract — alert failure is non-fatal).
        """
        ...

    def get_terminals(self) -> list[Terminal]:
        """Fetch all active terminals for this operator.

        Returns:
            List of Terminal objects with IDs, names, and locations.
        """
        ...

    def resolve_terminal_name(self, name: str) -> Terminal | None:
        """Look up a terminal by name.

        Args:
            name: Official or colloquial terminal name.

        Returns:
            Terminal if found, None otherwise.
        """
        ...
