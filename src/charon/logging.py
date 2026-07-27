"""Structured JSON logging with no-PII policy for CloudWatch.

Emits structured log records in JSON format containing only approved fields:
session_id, timestamp, phase, origin_terminal, destination_terminal, error_type,
latency_ms, and session_outcome.

Prohibited fields (never logged):
- GPS coordinates (SEC-PRIV-001)
- User voice input (SEC-PRIV-002)
- User identity or device identifiers
- Any PII

Requirement traceability:
    NFR-privacy.1 (no PII in logs)
    SEC-PRIV-001 (GPS never logged)
    SEC-PRIV-002 (no PII in CloudWatch)
    US-9.1
"""

from __future__ import annotations

import json
import logging
import time
from typing import Any


class StructuredLogger:
    """Emits structured JSON log events for a single Alexa session.

    All log output from this logger is safe for CloudWatch ingestion —
    no GPS coordinates, no voice input, no user identity.

    Args:
        session_id: The Alexa session identifier.
    """

    def __init__(self, session_id: str) -> None:
        self._session_id = session_id
        self._logger = logging.getLogger("charon.session")
        self._start_time = time.monotonic()

    def _emit(self, **fields: Any) -> None:
        """Emit a structured JSON log line with base fields."""
        record: dict[str, Any] = {
            "session_id": self._session_id,
            "timestamp": time.time(),
        }
        record.update(fields)
        self._logger.info(json.dumps(record, default=str))

    def log_phase(
        self,
        phase: str,
        *,
        origin_terminal: str | None = None,
        destination_terminal: str | None = None,
        latency_ms: float | None = None,
        error_type: str | None = None,
    ) -> None:
        """Log a session phase transition.

        Args:
            phase: Current phase name (origin, destination, readout, end).
            origin_terminal: Resolved origin terminal name (official only).
            destination_terminal: Resolved destination terminal name (official only).
            latency_ms: Phase duration in milliseconds.
            error_type: Error class name if this phase resulted in an error.
        """
        fields: dict[str, Any] = {"phase": phase}
        if origin_terminal is not None:
            fields["origin_terminal"] = origin_terminal
        if destination_terminal is not None:
            fields["destination_terminal"] = destination_terminal
        if latency_ms is not None:
            fields["latency_ms"] = round(latency_ms, 2)
        if error_type is not None:
            fields["error_type"] = error_type
        self._emit(**fields)

    def log_session_outcome(
        self,
        outcome: str,
        *,
        origin_terminal: str | None = None,
        destination_terminal: str | None = None,
        error_type: str | None = None,
    ) -> None:
        """Log the final session outcome.

        Args:
            outcome: One of 'completed', 'error', or 'cancelled'.
            origin_terminal: Resolved origin terminal name.
            destination_terminal: Resolved destination terminal name.
            error_type: Error class name if outcome is 'error'.
        """
        total_ms = (time.monotonic() - self._start_time) * 1000
        fields: dict[str, Any] = {
            "phase": "end",
            "session_outcome": outcome,
            "total_latency_ms": round(total_ms, 2),
        }
        if origin_terminal is not None:
            fields["origin_terminal"] = origin_terminal
        if destination_terminal is not None:
            fields["destination_terminal"] = destination_terminal
        if error_type is not None:
            fields["error_type"] = error_type
        self._emit(**fields)
