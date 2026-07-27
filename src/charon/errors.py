"""Error types and handler for honest spoken failure messages.

Every failure in Charon produces a distinct spoken error message naming unresolved
inputs where applicable. Zero silent failures. All errors end the session.

Error types map to the API covenant error_response_patterns:
    OriginUnresolvable    -> FR-error_handling.3, US-7.3
    DestinationUnresolvable -> FR-destination.2, US-2.2
    ApiUnavailable        -> FR-error_handling.1, US-7.1, US-3.4
    NoRouteFound          -> FR-error_handling.1, US-7.1
    UnexpectedError       -> FR-error_handling.2, US-7.2

Requirement traceability:
    FR-error_handling.1, FR-error_handling.2, FR-error_handling.3
    NFR-reliability.2
    US-7.1, US-7.2, US-7.3
"""

from __future__ import annotations

from dataclasses import dataclass


class CharonError(Exception):
    """Base class for all Charon domain errors."""

    def spoken_message(self) -> str:
        """Return the user-facing spoken error message for Alexa TTS."""
        raise NotImplementedError


class OriginUnresolvable(CharonError):
    """User-stated origin terminal name could not be matched to any known WSF terminal."""

    def __init__(self, user_input: str) -> None:
        self.user_input = user_input
        super().__init__(f"Origin unresolvable: {user_input!r}")

    def spoken_message(self) -> str:
        return (
            f'I couldn\'t find a terminal matching "{self.user_input}". '
            "Please re-invoke Charon and try the official WSF terminal name."
        )


class DestinationUnresolvable(CharonError):
    """Destination confidence fell below the resolution threshold."""

    def __init__(self, user_input: str) -> None:
        self.user_input = user_input
        super().__init__(f"Destination unresolvable: {user_input!r}")

    def spoken_message(self) -> str:
        return (
            f'I couldn\'t find a terminal matching "{self.user_input}". '
            "Please re-invoke Charon and try the official WSF terminal name."
        )


class ApiUnavailable(CharonError):
    """WSF API returned an HTTP error or exceeded the timeout budget."""

    def __init__(self, reason: str = "") -> None:
        self.reason = reason
        super().__init__(f"WSF API unavailable: {reason}")

    def spoken_message(self) -> str:
        return "Ferry schedule unavailable. Try again in a moment."


class NoRouteFound(CharonError):
    """WSF API returned no valid route between the resolved terminals."""

    def __init__(self, origin: str, destination: str) -> None:
        self.origin = origin
        self.destination = destination
        super().__init__(f"No route: {origin} -> {destination}")

    def spoken_message(self) -> str:
        return f"I couldn't find a ferry route from {self.origin} to {self.destination}."


class UnexpectedError(CharonError):
    """Catch-all for unhandled exceptions."""

    def __init__(self, detail: str = "") -> None:
        self.detail = detail
        super().__init__(f"Unexpected error: {detail}")

    def spoken_message(self) -> str:
        return "Something went wrong. Please try again."


@dataclass
class ErrorResponse:
    """Structured error response carrying a spoken message and session directive.

    Attributes:
        speech: Plain-text spoken message for Alexa TTS.
        should_end_session: Always True for error responses.
    """

    speech: str
    should_end_session: bool = True


def handle_error(error: Exception) -> ErrorResponse:
    """Map any exception to a spoken error response.

    CharonError subclasses produce their own spoken messages.
    All other exceptions are wrapped as UnexpectedError.

    Returns:
        ErrorResponse with the spoken message and shouldEndSession=True.
    """
    if isinstance(error, CharonError):
        return ErrorResponse(speech=error.spoken_message())
    return ErrorResponse(speech=UnexpectedError(str(error)).spoken_message())
