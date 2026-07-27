"""S3 configuration loader with module-level cold-start caching.

Implements the loading pattern from arch covenant Section 7 and storage covenant
STR-MEM-1: config files are loaded from S3 on Lambda cold start and cached in
module-level variables for reuse across warm invocations. No TTL-based
invalidation — the cache refreshes on the next cold start.

Requirement traceability:
    FR-origin.3, FR-destination.3, NFR-performance.1
    US-1.3, US-2.3, US-8.1
    STR-S3-2, STR-S3-3, STR-MEM-1
"""

from __future__ import annotations

import json
import logging
import os
from typing import Any

import boto3

logger = logging.getLogger(__name__)

_terminals_cache: list[dict[str, Any]] | None = None
_colloquial_cache: dict[str, dict[str, Any]] | None = None


def _load_from_s3() -> None:
    """Load terminals.json and colloquial-names.json from S3 into module-level cache.

    Called once on cold start. Subsequent warm invocations reuse the cached data
    without additional S3 reads (~100ms savings per warm request).
    """
    global _terminals_cache, _colloquial_cache  # noqa: PLW0603

    bucket = os.environ["CONFIG_BUCKET"]
    s3 = boto3.client("s3")

    logger.info("Loading config from S3 bucket: %s", bucket)

    terminals_obj = s3.get_object(Bucket=bucket, Key="terminals.json")
    _terminals_cache = json.loads(terminals_obj["Body"].read())

    colloquial_obj = s3.get_object(Bucket=bucket, Key="colloquial-names.json")
    _colloquial_cache = json.loads(colloquial_obj["Body"].read())

    logger.info(
        "Config loaded: %d terminals, %d colloquial mappings",
        len(_terminals_cache),
        len(_colloquial_cache),
    )


def get_terminals() -> list[dict[str, Any]]:
    """Return the cached list of WSF terminal objects.

    Each terminal has: terminal_id, name, lat, lon, radius_km.
    Triggers S3 load on first call (cold start).
    """
    if _terminals_cache is None:
        _load_from_s3()
    assert _terminals_cache is not None  # noqa: S101
    return _terminals_cache


def get_colloquial_names() -> dict[str, dict[str, Any]]:
    """Return the cached colloquial-name-to-terminal mapping.

    Keys are lowercase colloquial inputs. Values have terminal_name and confidence.
    Triggers S3 load on first call (cold start).
    """
    if _colloquial_cache is None:
        _load_from_s3()
    assert _colloquial_cache is not None  # noqa: S101
    return _colloquial_cache


def get_terminal_by_id(terminal_id: int) -> dict[str, Any] | None:
    """Look up a terminal by its WSF API numeric ID."""
    for terminal in get_terminals():
        if terminal["terminal_id"] == terminal_id:
            return terminal
    return None


def get_terminal_by_name(name: str) -> dict[str, Any] | None:
    """Look up a terminal by its official WSF name (case-insensitive)."""
    name_lower = name.lower()
    for terminal in get_terminals():
        if terminal["name"].lower() == name_lower:
            return terminal
    return None


def _reset_cache() -> None:
    """Clear the module-level cache. Used only in tests."""
    global _terminals_cache, _colloquial_cache  # noqa: PLW0603
    _terminals_cache = None
    _colloquial_cache = None
