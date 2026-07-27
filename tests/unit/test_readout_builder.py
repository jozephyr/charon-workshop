"""Unit tests for DepartureReadoutBuilder.

Test cases mapped to covenant test IDs:
    TC-READOUT-1: Resolved destination name spoken first
    TC-READOUT-2: Exactly 3 departures read when 3+ available
    TC-READOUT-3: Fewer than 3 remaining today reads only remaining
    TC-READOUT-4: Zero remaining today continues to next day
    TC-READOUT-5: Times in 12-hour AM/PM natural spoken format
    TC-READOUT-6: No SSML markup in response
    TC-ALERTS-1: Alert inline on every affected departure
    TC-ALERTS-2: Cancellations always surfaced
    TC-ALERTS-3: Delays > 15 minutes always surfaced
    TC-ALERTS-4: Unaffected departures read as "on time"

Requirement traceability:
    FR-departure_readout.1-4, FR-alerts.1-3
    US-4.1-4.4, US-5.1-5.3
"""

from __future__ import annotations

from datetime import UTC, datetime

from charon.models import Departure, DepartureResult, DepartureStatus
from charon.readout import build_readout
from tests.conftest import make_departure


class TestDestinationPreamble:
    """TC-READOUT-1: Destination name spoken first in readout."""

    def test_readout_starts_with_heading_to(self, departure_result_3_today):
        readout = build_readout("Bremerton Terminal", departure_result_3_today)
        assert readout.startswith("Heading to Bremerton Terminal.")

    def test_destination_name_appears_before_times(self, departure_result_3_today):
        readout = build_readout("Colman Dock", departure_result_3_today)
        heading_idx = readout.index("Heading to Colman Dock.")
        time_idx = readout.index(":")
        assert heading_idx < time_idx


class TestDepartureCount:
    """TC-READOUT-2/3: Correct number of departures read."""

    def test_3_departures_today_reads_exactly_3(self, five_departures_today):
        result = DepartureResult(
            departures=five_departures_today,
            alerts=[],
            alerts_available=True,
        )
        readout = build_readout("Bremerton Terminal", result)

        assert "Next ferries are" in readout
        on_time_count = readout.count("on time")
        assert on_time_count == 3

    def test_1_departure_today_reads_only_1(self, one_departure_today):
        result = DepartureResult(
            departures=one_departure_today,
            alerts=[],
            alerts_available=True,
        )
        readout = build_readout("Bremerton Terminal", result)

        assert "Remaining ferries today" in readout
        on_time_count = readout.count("on time")
        assert on_time_count == 1

    def test_2_departures_today_reads_2(self):
        deps = [make_departure(20, 0), make_departure(22, 0)]
        result = DepartureResult(departures=deps, alerts=[], alerts_available=True)
        readout = build_readout("Bremerton Terminal", result)

        assert "Remaining ferries today" in readout
        on_time_count = readout.count("on time")
        assert on_time_count == 2


class TestNextDayContinuation:
    """TC-READOUT-4: Zero today continues into next day."""

    def test_0_today_3_tomorrow(self, tomorrow_departures):
        result = DepartureResult(departures=[], alerts=[], alerts_available=True)
        readout = build_readout("Bremerton Terminal", result, tomorrow_departures)

        assert "No more ferries today." in readout
        assert "First ferries tomorrow" in readout
        on_time_count = readout.count("on time")
        assert on_time_count == 3

    def test_0_today_0_tomorrow(self):
        result = DepartureResult(departures=[], alerts=[], alerts_available=True)
        readout = build_readout("Bremerton Terminal", result, [])

        assert "No more ferries today" in readout
        assert "no departures found for tomorrow" in readout

    def test_0_today_5_tomorrow_reads_only_3(self):
        deps = [make_departure(h, 0, day_offset=1) for h in range(5, 10)]
        result = DepartureResult(departures=[], alerts=[], alerts_available=True)
        readout = build_readout("Kingston Terminal", result, deps)

        assert "First ferries tomorrow" in readout
        on_time_count = readout.count("on time")
        assert on_time_count == 3


class TestTimeFormat:
    """TC-READOUT-5: 12-hour AM/PM natural spoken format."""

    def test_afternoon_time_format(self):
        dep = Departure(
            departure_time=datetime(2026, 3, 1, 14, 15, tzinfo=UTC),
            vessel_name="M/V Test",
        )
        result = DepartureResult(departures=[dep], alerts=[], alerts_available=True)
        readout = build_readout("Bremerton Terminal", result)

        assert "2:15 PM" in readout

    def test_morning_time_format(self):
        dep = Departure(
            departure_time=datetime(2026, 3, 1, 9, 30, tzinfo=UTC),
            vessel_name="M/V Test",
        )
        result = DepartureResult(departures=[dep], alerts=[], alerts_available=True)
        readout = build_readout("Bremerton Terminal", result)

        assert "9:30 AM" in readout

    def test_midnight_format(self):
        dep = Departure(
            departure_time=datetime(2026, 3, 1, 0, 5, tzinfo=UTC),
            vessel_name="M/V Test",
        )
        result = DepartureResult(departures=[dep], alerts=[], alerts_available=True)
        readout = build_readout("Bremerton Terminal", result)

        assert "12:05 AM" in readout

    def test_noon_format(self):
        dep = Departure(
            departure_time=datetime(2026, 3, 1, 12, 0, tzinfo=UTC),
            vessel_name="M/V Test",
        )
        result = DepartureResult(departures=[dep], alerts=[], alerts_available=True)
        readout = build_readout("Bremerton Terminal", result)

        assert "12:00 PM" in readout

    def test_no_24_hour_format(self, departure_result_3_today):
        readout = build_readout("Bremerton Terminal", departure_result_3_today)

        for part in readout.split():
            if ":" in part and part[0].isdigit():
                hour = int(part.split(":")[0])
                assert hour <= 12, f"24-hour format detected: {part}"


class TestNoSSML:
    """TC-READOUT-6: No SSML markup in response."""

    def test_no_ssml_tags(self, departure_result_3_today):
        readout = build_readout("Bremerton Terminal", departure_result_3_today)

        ssml_tags = ["<speak>", "<break", "<prosody", "<amazon:", "<say-as", "</speak>"]
        for tag in ssml_tags:
            assert tag not in readout, f"SSML tag found in readout: {tag}"

    def test_output_is_plain_text(self, departure_result_3_today):
        readout = build_readout("Bremerton Terminal", departure_result_3_today)
        assert isinstance(readout, str)
        assert "<" not in readout


class TestCancellationInline:
    """TC-ALERTS-2: Cancellation annotation inline."""

    def test_cancelled_departure_reads_cancelled(self):
        dep = Departure(
            departure_time=datetime(2026, 3, 1, 14, 15, tzinfo=UTC),
            vessel_name="M/V Test",
            status=DepartureStatus.CANCELLED,
        )
        result = DepartureResult(departures=[dep], alerts=[], alerts_available=True)
        readout = build_readout("Bremerton Terminal", result)

        assert "2:15 PM cancelled" in readout
        assert "on time" not in readout


class TestDelayInline:
    """TC-ALERTS-3: Delay > 15 min surfaced inline."""

    def test_delayed_departure_reads_delay(self):
        dep = Departure(
            departure_time=datetime(2026, 3, 1, 15, 0, tzinfo=UTC),
            vessel_name="M/V Test",
            status=DepartureStatus.DELAYED,
            delay_minutes=30,
        )
        result = DepartureResult(departures=[dep], alerts=[], alerts_available=True)
        readout = build_readout("Bremerton Terminal", result)

        assert "3:00 PM delayed 30 minutes" in readout

    def test_delay_15_min_shown(self):
        dep = Departure(
            departure_time=datetime(2026, 3, 1, 16, 0, tzinfo=UTC),
            vessel_name="M/V Test",
            status=DepartureStatus.DELAYED,
            delay_minutes=15,
        )
        result = DepartureResult(departures=[dep], alerts=[], alerts_available=True)
        readout = build_readout("Bremerton Terminal", result)

        assert "delayed 15 minutes" in readout


class TestOnTimeAnnotation:
    """TC-ALERTS-4: Unaffected departures read as "on time"."""

    def test_unaffected_reads_on_time(self):
        dep = Departure(
            departure_time=datetime(2026, 3, 1, 14, 0, tzinfo=UTC),
            vessel_name="M/V Test",
            status=DepartureStatus.ON_TIME,
        )
        result = DepartureResult(departures=[dep], alerts=[], alerts_available=True)
        readout = build_readout("Bremerton Terminal", result)

        assert "2:00 PM on time" in readout

    def test_on_time_not_on_cancelled(self):
        dep = Departure(
            departure_time=datetime(2026, 3, 1, 14, 0, tzinfo=UTC),
            vessel_name="M/V Test",
            status=DepartureStatus.CANCELLED,
        )
        result = DepartureResult(departures=[dep], alerts=[], alerts_available=True)
        readout = build_readout("Bremerton Terminal", result)

        assert "on time" not in readout


class TestAllDeparturesAnnotated:
    """TC-ALERTS-1: Alert inline on EVERY affected departure, not just first."""

    def test_3_delayed_departures_all_annotated(self):
        deps = [
            Departure(
                departure_time=datetime(2026, 3, 1, 14 + i, 15, tzinfo=UTC),
                vessel_name="M/V Test",
                status=DepartureStatus.DELAYED,
                delay_minutes=30,
            )
            for i in range(3)
        ]
        result = DepartureResult(departures=deps, alerts=[], alerts_available=True)
        readout = build_readout("Bremerton Terminal", result)

        assert readout.count("delayed 30 minutes") == 3


class TestAlertsUnavailable:
    """When alerts_available=False, status annotations are omitted."""

    def test_no_status_when_alerts_unavailable(self, departure_result_no_alerts):
        readout = build_readout("Bremerton Terminal", departure_result_no_alerts)

        assert "on time" not in readout
        assert "cancelled" not in readout
        assert "delayed" not in readout
