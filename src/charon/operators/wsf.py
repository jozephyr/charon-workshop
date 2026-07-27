"""WSFOperator — Washington State Ferries API integration.

Implements the FerryOperator protocol for the WSF REST API. Fetches live
departure times and service alerts with a ~1500ms hard timeout and no retry.
Alert fetch failure is non-fatal (partial success contract).

Requirement traceability:
    FR-wsf_api.1 (live fetch every query, no caching)
    FR-wsf_api.2 (all active WSF routes)
    FR-wsf_api.3 (service alerts alongside departures)
    NFR-performance.1, NFR-performance.2 (~1500ms timeout)
    NFR-extensibility.1 (FerryOperator protocol)
    SEC-TRANS-001 (TLS 1.2+ on all outbound connections)
    SEC-VENDOR-001 (~1500ms timeout, degradation path)
    US-3.1, US-3.2, US-3.3, US-3.4, US-11.1
"""

from __future__ import annotations

import logging
from datetime import UTC, datetime
from typing import Any
from urllib.parse import urlencode

import urllib3

from charon.errors import ApiUnavailable, NoRouteFound
from charon.models import (
    Alert,
    AlertType,
    Departure,
    DepartureResult,
    Terminal,
)

logger = logging.getLogger(__name__)

_TIMEOUT_SECONDS = 1.5
_ALERT_TIMEOUT_SECONDS = 1.0


class WSFOperator:
    """Washington State Ferries API operator.

    Fetches departure schedules and service alerts from the WSF REST API.
    Uses urllib3 directly (available via boto3's vendored copy on Lambda)
    for minimal dependency footprint.

    Args:
        api_base_url: WSF API base URL.
        api_access_code: WSF API public access code.
        timeout: HTTP request timeout in seconds. Defaults to 1.5s.
    """

    def __init__(
        self,
        api_base_url: str,
        api_access_code: str,
        timeout: float = _TIMEOUT_SECONDS,
    ) -> None:
        self._base_url = api_base_url.rstrip("/")
        self._access_code = api_access_code
        self._timeout = timeout
        self._http = urllib3.PoolManager(
            timeout=urllib3.Timeout(total=timeout),
            retries=False,
        )

    def _build_url(self, path: str) -> str:
        """Build full API URL with access code query parameter."""
        base = f"{self._base_url}{path}"
        separator = "&" if "?" in base else "?"
        return f"{base}{separator}{urlencode({'apiaccesscode': self._access_code})}"

    def _fetch_json(self, url: str, *, is_alert: bool = False) -> Any:
        """Execute an HTTP GET and return parsed JSON.

        Args:
            url: Full API URL with query parameters.
            is_alert: If True, failures are non-fatal (logged, returns None).

        Returns:
            Parsed JSON response, or None if is_alert and the request failed.

        Raises:
            ApiUnavailable: On timeout or HTTP error for non-alert requests.
            NoRouteFound: On HTTP 404 for non-alert requests.
        """
        try:
            response = self._http.request("GET", url)
        except urllib3.exceptions.TimeoutError:
            if is_alert:
                logger.warning("Alert fetch timed out; proceeding without alerts")
                return None
            raise ApiUnavailable("WSF API request timed out") from None
        except urllib3.exceptions.HTTPError as exc:
            if is_alert:
                logger.warning("Alert fetch failed: %s; proceeding without alerts", exc)
                return None
            raise ApiUnavailable(f"HTTP error: {exc}") from None

        status = response.status

        if status == 404 and not is_alert:
            raise NoRouteFound("unknown", "unknown")

        if status >= 400:
            if is_alert:
                logger.warning(
                    "Alert endpoint returned HTTP %d; proceeding without alerts",
                    status,
                )
                return None
            raise ApiUnavailable(f"WSF API returned HTTP {status}")

        import json

        return json.loads(response.data.decode("utf-8"))

    def get_departures(self, origin_id: int, destination_id: int) -> DepartureResult:
        """Fetch today's remaining departures for a terminal pair.

        Fetches from /scheduletoday with OnlyRemainingTimes=true, then
        concurrently fetches alerts. If no departures remain today, fetches
        tomorrow's schedule for next-day continuation.

        Args:
            origin_id: WSF numeric terminal ID for departure.
            destination_id: WSF numeric terminal ID for arrival.

        Returns:
            DepartureResult with departures and optional alerts.

        Raises:
            ApiUnavailable: On timeout or HTTP error for schedule endpoint.
            NoRouteFound: On HTTP 404 (no valid route between terminals).
        """
        schedule_url = self._build_url(
            f"/Schedule/rest/scheduletoday/{origin_id}/{destination_id}/true"
        )

        raw_schedule = self._fetch_json(schedule_url)
        departures = self._parse_departures(raw_schedule)

        alerts = self.get_service_alerts()
        alerts_available = alerts is not None
        if alerts is None:
            alerts = []

        return DepartureResult(
            departures=departures,
            alerts=alerts,
            alerts_available=alerts_available,
        )

    def get_departures_for_date(
        self, date_str: str, origin_id: int, destination_id: int
    ) -> list[Departure]:
        """Fetch departures for a specific date (next-day continuation).

        Args:
            date_str: Trip date in YYYY-MM-DD format.
            origin_id: WSF numeric terminal ID for departure.
            destination_id: WSF numeric terminal ID for arrival.

        Returns:
            List of Departure objects for the specified date.

        Raises:
            ApiUnavailable: On timeout or HTTP error.
            NoRouteFound: On HTTP 404.
        """
        schedule_url = self._build_url(
            f"/Schedule/rest/schedule/{date_str}/{origin_id}/{destination_id}"
        )
        raw_schedule = self._fetch_json(schedule_url)
        return self._parse_departures(raw_schedule)

    def get_service_alerts(self) -> list[Alert] | None:
        """Fetch active service alerts.

        Alert fetch failure is non-fatal per the partial success contract.

        Returns:
            List of Alert objects, or None if the fetch failed.
        """
        alerts_url = self._build_url("/Schedule/rest/alerts")

        try:
            http = urllib3.PoolManager(
                timeout=urllib3.Timeout(total=_ALERT_TIMEOUT_SECONDS),
                retries=False,
            )
            response = http.request("GET", alerts_url)
        except (urllib3.exceptions.TimeoutError, urllib3.exceptions.HTTPError) as exc:
            logger.warning("Alert fetch failed: %s; proceeding without alerts", exc)
            return None

        if response.status >= 400:
            logger.warning(
                "Alert endpoint returned HTTP %d; proceeding without alerts",
                response.status,
            )
            return None

        import json

        raw_alerts = json.loads(response.data.decode("utf-8"))
        return self._parse_alerts(raw_alerts)

    def get_terminals(self) -> list[Terminal]:
        """Fetch all active WSF terminals.

        Primarily used at build time for config seeding, not at runtime.
        """
        today = datetime.now(tz=UTC).strftime("%Y-%m-%d")
        url = self._build_url(f"/Schedule/rest/terminals/{today}")
        raw = self._fetch_json(url)
        return [
            Terminal(
                terminal_id=t.get("TerminalID", 0),
                name=t.get("Description", ""),
                lat=t.get("Latitude", 0.0),
                lon=t.get("Longitude", 0.0),
            )
            for t in (raw or [])
        ]

    def resolve_terminal_name(self, name: str) -> Terminal | None:
        """Look up a terminal by name from the live API.

        For runtime resolution, prefer the config-based DestinationResolver.
        """
        terminals = self.get_terminals()
        name_lower = name.lower()
        for terminal in terminals:
            if terminal.name.lower() == name_lower:
                return terminal
        return None

    @staticmethod
    def _parse_departures(raw: Any) -> list[Departure]:
        """Parse WSF API schedule response into Departure objects.

        The WSF API returns an array of schedule objects, each containing
        a Times array with individual departure entries.
        """
        departures: list[Departure] = []

        if not raw:
            return departures

        schedule_items = raw if isinstance(raw, list) else [raw]

        for schedule in schedule_items:
            times = schedule.get("Times", []) if isinstance(schedule, dict) else []
            for time_entry in times:
                dep_time_str = time_entry.get("DepartingTime", "")
                if not dep_time_str:
                    continue

                departure_time = _parse_wsf_datetime(dep_time_str)
                if departure_time is None:
                    continue

                vessel = time_entry.get("VesselName", "Unknown")

                departures.append(
                    Departure(
                        departure_time=departure_time,
                        vessel_name=vessel,
                        departing_terminal_id=time_entry.get("DepartingTerminalID", 0),
                        arriving_terminal_id=time_entry.get("ArrivingTerminalID", 0),
                    )
                )

        departures.sort(key=lambda d: d.departure_time)
        return departures

    @staticmethod
    def _parse_alerts(raw: Any) -> list[Alert]:
        """Parse WSF API alerts response into Alert objects."""
        alerts: list[Alert] = []

        if not raw:
            return alerts

        alert_items = raw if isinstance(raw, list) else [raw]

        for item in alert_items:
            bulletin_id = str(item.get("BulletinID", ""))
            message = item.get("BulletinText", "") or item.get("AlertDescription", "")

            alert_type_str = (item.get("AlertType", "general") or "general").lower()
            alert_type_map = {
                "cancellation": AlertType.CANCELLATION,
                "delay": AlertType.DELAY,
                "schedule_change": AlertType.SCHEDULE_CHANGE,
            }
            alert_type = alert_type_map.get(alert_type_str, AlertType.GENERAL)

            affected = []
            route_info = item.get("RouteInfo", [])
            if isinstance(route_info, list):
                for route in route_info:
                    route_id = route.get("RouteID")
                    if route_id is not None:
                        affected.append(str(route_id))

            alerts.append(
                Alert(
                    bulletin_id=bulletin_id,
                    affected_routes=affected,
                    alert_type=alert_type,
                    message=message,
                )
            )

        return alerts


def _parse_wsf_datetime(date_str: str) -> datetime | None:
    """Parse WSF API datetime strings into Python datetime objects.

    WSF uses .NET-style date strings: /Date(1234567890000-0700)/
    or ISO 8601 formats.
    """
    if not date_str:
        return None

    if date_str.startswith("/Date(") and date_str.endswith(")/"):
        inner = date_str[6:-2]
        sign_idx = inner.find("+")
        if sign_idx == -1:
            sign_idx = inner.find("-", 1)

        ms_str = inner[:sign_idx] if sign_idx > 0 else inner

        try:
            ms = int(ms_str)
            return datetime.fromtimestamp(ms / 1000.0, tz=UTC)
        except (ValueError, OSError):
            return None

    try:
        return datetime.fromisoformat(date_str)
    except ValueError:
        return None
