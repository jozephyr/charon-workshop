"""SessionController — canonical session flow state machine.

Enforces the strict session flow order: Origin -> Destination -> Readout -> End.
Sets shouldEndSession=true on all final responses (readout, error) and
shouldEndSession=false only on origin/destination prompts. No follow-up windows,
no suggestions, no re-engagement prompts.

Requirement traceability:
    FR-session.1 (end session immediately after readout)
    FR-session.2 (enforce canonical flow order)
    FR-session.3 (re-invocation required for new query)
    US-6.1, US-6.2, US-6.3
"""

from __future__ import annotations

import logging
from dataclasses import dataclass
from enum import Enum

logger = logging.getLogger(__name__)


class SessionPhase(Enum):
    """Phases of the canonical session flow."""

    ORIGIN = "origin"
    DESTINATION = "destination"
    READOUT = "readout"
    END = "end"


@dataclass
class SessionResponse:
    """A session response carrying speech text and session directives.

    Attributes:
        speech: Plain-text spoken response for Alexa TTS.
        should_end_session: True for final responses, False for prompts.
        reprompt: Optional reprompt text for when Alexa doesn't hear input.
    """

    speech: str
    should_end_session: bool
    reprompt: str | None = None


class SessionController:
    """Manages the canonical Alexa session flow.

    Tracks the current phase and produces SessionResponse objects with
    correct shouldEndSession values. The flow progresses strictly through:
    Origin -> Destination -> Readout -> End.

    No step is skippable or reorderable.
    """

    def __init__(self) -> None:
        self._phase = SessionPhase.ORIGIN

    @property
    def phase(self) -> SessionPhase:
        """Current session phase."""
        return self._phase

    def prompt_for_destination(self) -> SessionResponse:
        """Produce the destination prompt after origin is resolved.

        Returns:
            SessionResponse with shouldEndSession=False.
        """
        self._phase = SessionPhase.DESTINATION
        return SessionResponse(
            speech="Where are you headed?",
            should_end_session=False,
            reprompt="Tell me a destination, like Bainbridge or Bremerton.",
        )

    def prompt_for_origin(self) -> SessionResponse:
        """Produce the origin prompt when GPS is unavailable.

        Returns:
            SessionResponse with shouldEndSession=False.
        """
        self._phase = SessionPhase.ORIGIN
        return SessionResponse(
            speech="Which terminal are you departing from?",
            should_end_session=False,
            reprompt="Tell me your departure terminal, like Colman Dock or Fauntleroy.",
        )

    def deliver_readout(self, readout_text: str) -> SessionResponse:
        """Deliver the departure readout and end the session.

        Args:
            readout_text: Formatted spoken departure text.

        Returns:
            SessionResponse with shouldEndSession=True.
        """
        self._phase = SessionPhase.END
        logger.info("Session complete: readout delivered")
        return SessionResponse(
            speech=readout_text,
            should_end_session=True,
        )

    def deliver_error(self, error_speech: str) -> SessionResponse:
        """Deliver an error message and end the session.

        Args:
            error_speech: Spoken error message text.

        Returns:
            SessionResponse with shouldEndSession=True.
        """
        self._phase = SessionPhase.END
        logger.info("Session ended with error")
        return SessionResponse(
            speech=error_speech,
            should_end_session=True,
        )

    def advance_to_destination(self) -> None:
        """Mark origin as resolved, advance to destination phase."""
        self._phase = SessionPhase.DESTINATION

    def advance_to_readout(self) -> None:
        """Mark destination as resolved, advance to readout phase."""
        self._phase = SessionPhase.READOUT

    def is_expecting_origin(self) -> bool:
        """Check if the session is waiting for an origin input."""
        return self._phase == SessionPhase.ORIGIN

    def is_expecting_destination(self) -> bool:
        """Check if the session is waiting for a destination input."""
        return self._phase == SessionPhase.DESTINATION

    def is_ended(self) -> bool:
        """Check if the session has ended."""
        return self._phase == SessionPhase.END
