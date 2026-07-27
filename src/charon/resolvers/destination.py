"""DestinationResolver — fuzzy match spoken destination to WSF terminal.

Two-tier matching strategy:
  1. Exact dictionary lookup (case-insensitive) from colloquial-names.json
  2. rapidfuzz extractOne() fallback against combined official + colloquial names

Confidence threshold >= 85 for silent resolution; below triggers
DestinationUnresolvable. Matched terminal name is mapped back to terminal_id
for WSF API calls.

Requirement traceability:
    FR-destination.1 (fuzzy match with silent resolution)
    FR-destination.2 (named error on low confidence)
    FR-destination.3 (colloquial name mapping)
    SEC-INPUT-002 (destination matched against known terminal set)
    US-2.1, US-2.2, US-2.3
"""

from __future__ import annotations

import logging
from dataclasses import dataclass

from rapidfuzz import fuzz, process

from charon.config import get_colloquial_names, get_terminals
from charon.errors import DestinationUnresolvable
from charon.models import Terminal

logger = logging.getLogger(__name__)

_DEFAULT_CONFIDENCE_THRESHOLD = 85


@dataclass(frozen=True)
class DestinationResult:
    """Result of destination terminal resolution.

    Attributes:
        terminal: The resolved Terminal object.
        terminal_name: Official WSF terminal name.
        terminal_id: WSF API numeric terminal ID.
        confidence: Match confidence score (0-100).
        match_source: How the match was made ('exact' or 'fuzzy').
    """

    terminal: Terminal
    terminal_name: str
    terminal_id: int
    confidence: float
    match_source: str


class DestinationResolver:
    """Resolves spoken destination input to an official WSF terminal.

    Uses the colloquial-names.json mapping for exact lookups and falls back
    to rapidfuzz for fuzzy matching against the combined vocabulary of
    official terminal names and colloquial entries.

    Args:
        confidence_threshold: Minimum score for silent resolution.
            Defaults to 85.
    """

    def __init__(self, confidence_threshold: float = _DEFAULT_CONFIDENCE_THRESHOLD) -> None:
        self._threshold = confidence_threshold

    def resolve(self, spoken_input: str) -> DestinationResult:
        """Resolve a spoken destination to a WSF terminal.

        Args:
            spoken_input: The user's spoken destination text from Alexa.

        Returns:
            DestinationResult with the resolved terminal.

        Raises:
            DestinationUnresolvable: When confidence is below threshold
                or no match is found.
        """
        if not spoken_input or not spoken_input.strip():
            raise DestinationUnresolvable(spoken_input or "")

        normalized = spoken_input.lower().strip()

        result = self._exact_lookup(normalized)
        if result is not None:
            return result

        result = self._fuzzy_match(normalized, spoken_input)
        if result is not None:
            return result

        raise DestinationUnresolvable(spoken_input)

    def _exact_lookup(self, normalized: str) -> DestinationResult | None:
        """Tier 1: Exact dictionary lookup against colloquial-names.json.

        Returns:
            DestinationResult if exact match found, None otherwise.
        """
        colloquial = get_colloquial_names()
        entry = colloquial.get(normalized)

        if entry is None:
            return None

        terminal_name = entry["terminal_name"]
        confidence = entry.get("confidence", 1.0) * 100

        terminal = self._find_terminal_by_name(terminal_name)
        if terminal is None:
            return None

        logger.info(
            "Destination resolved via exact lookup: %s -> %s",
            normalized,
            terminal_name,
        )

        return DestinationResult(
            terminal=terminal,
            terminal_name=terminal_name,
            terminal_id=terminal.terminal_id,
            confidence=confidence,
            match_source="exact",
        )

    def _fuzzy_match(self, normalized: str, original_input: str) -> DestinationResult | None:
        """Tier 2: rapidfuzz fuzzy matching against combined vocabulary.

        Builds a choice set from official terminal names and colloquial keys,
        then uses extractOne with token_sort_ratio for best match.

        Returns:
            DestinationResult if match confidence >= threshold, None otherwise.

        Raises:
            DestinationUnresolvable: When best match is below threshold.
        """
        choices = self._build_choice_set()
        if not choices:
            raise DestinationUnresolvable(original_input)

        result = process.extractOne(
            normalized,
            choices.keys(),
            scorer=fuzz.token_sort_ratio,
        )

        if result is None:
            raise DestinationUnresolvable(original_input)

        matched_key, score, _ = result

        if score < self._threshold:
            logger.info(
                "Destination fuzzy match below threshold: %s -> %s (score=%d, threshold=%d)",
                normalized,
                matched_key,
                score,
                self._threshold,
            )
            raise DestinationUnresolvable(original_input)

        terminal_name = choices[matched_key]
        terminal = self._find_terminal_by_name(terminal_name)
        if terminal is None:
            raise DestinationUnresolvable(original_input)

        logger.info(
            "Destination resolved via fuzzy match: %s -> %s (score=%d)",
            normalized,
            terminal_name,
            score,
        )

        return DestinationResult(
            terminal=terminal,
            terminal_name=terminal_name,
            terminal_id=terminal.terminal_id,
            confidence=score,
            match_source="fuzzy",
        )

    @staticmethod
    def _build_choice_set() -> dict[str, str]:
        """Build the fuzzy matching choice set.

        Combines official terminal names (key=name, value=name) with
        colloquial entries (key=colloquial, value=official name).

        Returns:
            Dict mapping candidate strings to official terminal names.
        """
        choices: dict[str, str] = {}

        for terminal in get_terminals():
            name = terminal["name"]
            choices[name.lower()] = name

        for colloquial_key, entry in get_colloquial_names().items():
            choices[colloquial_key] = entry["terminal_name"]

        return choices

    @staticmethod
    def _find_terminal_by_name(name: str) -> Terminal | None:
        """Find a Terminal model by official name.

        Args:
            name: Official WSF terminal name (case-insensitive).

        Returns:
            Terminal if found, None otherwise.
        """
        name_lower = name.lower()
        for t in get_terminals():
            if t["name"].lower() == name_lower:
                return Terminal(
                    terminal_id=t["terminal_id"],
                    name=t["name"],
                    lat=t["lat"],
                    lon=t["lon"],
                    radius_km=t.get("radius_km", 3.0),
                )
        return None
