"""CloudWatch metrics instrumentation for Charon session telemetry.

Emits per-session and per-phase latency metrics, session completion rate,
and error rate to the Charon CloudWatch namespace. All metrics use the
Environment dimension for multi-env partitioning.

Requirement traceability:
    NFR-performance.1 (≤3s end-to-end latency tracking)
    NFR-performance.2 (API latency monitoring)
    NFR-reliability.1 (session completion rate)
    SEC-MON-001 (CloudWatch metrics for latency, error rate, completion)
    US-8.1, US-8.2
"""

from __future__ import annotations

import logging
import os
import time
from contextlib import contextmanager
from typing import TYPE_CHECKING, Any

import boto3

if TYPE_CHECKING:
    from collections.abc import Callable, Generator

logger = logging.getLogger(__name__)

_NAMESPACE = "Charon"
_cw_client = None


def _get_client() -> Any:
    """Lazily initialise the CloudWatch client."""
    global _cw_client  # noqa: PLW0603
    if _cw_client is None:
        _cw_client = boto3.client("cloudwatch")
    return _cw_client


def _dimensions() -> list[dict[str, str]]:
    """Return the standard metric dimensions."""
    return [{"Name": "Environment", "Value": os.environ.get("ENVIRONMENT", "dev")}]


def emit_metric(name: str, value: float, unit: str = "Milliseconds") -> None:
    """Emit a single CloudWatch metric datum.

    Args:
        name: Metric name (e.g. SessionLatencyMs).
        value: Metric value.
        unit: CloudWatch unit string. Defaults to Milliseconds.
    """
    try:
        _get_client().put_metric_data(
            Namespace=_NAMESPACE,
            MetricData=[
                {
                    "MetricName": name,
                    "Value": value,
                    "Unit": unit,
                    "Dimensions": _dimensions(),
                }
            ],
        )
    except Exception:
        logger.warning("Failed to emit metric %s", name, exc_info=True)


def emit_session_latency(latency_ms: float) -> None:
    """Emit overall session latency in milliseconds."""
    emit_metric("SessionLatencyMs", latency_ms)


def emit_origin_resolution_latency(latency_ms: float) -> None:
    """Emit origin resolution phase latency."""
    emit_metric("OriginResolutionLatencyMs", latency_ms)


def emit_destination_resolution_latency(latency_ms: float) -> None:
    """Emit destination resolution phase latency."""
    emit_metric("DestinationResolutionLatencyMs", latency_ms)


def emit_wsf_api_fetch_latency(latency_ms: float) -> None:
    """Emit WSF API fetch phase latency."""
    emit_metric("WSFApiFetchLatencyMs", latency_ms)


def emit_session_completion() -> None:
    """Emit a session completion count (reached departure readout)."""
    emit_metric("SessionCompletionRate", 1.0, unit="Count")


def emit_session_error(error_type: str) -> None:
    """Emit a session error count with the error type as a dimension.

    Args:
        error_type: The error class name (e.g. DestinationUnresolvable).
    """
    try:
        dims = _dimensions()
        dims.append({"Name": "ErrorType", "Value": error_type})
        _get_client().put_metric_data(
            Namespace=_NAMESPACE,
            MetricData=[
                {
                    "MetricName": "ErrorRate",
                    "Value": 1.0,
                    "Unit": "Count",
                    "Dimensions": dims,
                }
            ],
        )
    except Exception:
        logger.warning("Failed to emit error metric for %s", error_type, exc_info=True)


@contextmanager
def measure_latency(metric_emitter: Callable[[float], None]) -> Generator[None, None, None]:
    """Context manager that measures wall-clock time and emits a latency metric.

    Args:
        metric_emitter: Callable that accepts a float (milliseconds).

    Yields:
        Control to the wrapped block.
    """
    start = time.monotonic()
    try:
        yield
    finally:
        elapsed_ms = (time.monotonic() - start) * 1000
        metric_emitter(elapsed_ms)
