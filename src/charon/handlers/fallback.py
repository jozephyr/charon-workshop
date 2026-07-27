"""FallbackIntentHandler — unrecognized user input.

Delivers a spoken error message and ends the session. Zero silent failures.

Requirement traceability:
    FR-error_handling.2 (every error produces spoken response)
    NFR-reliability.2 (zero silent failures)
    API-ALEXA-3 (FallbackIntent handler)
    US-7.2
"""

from __future__ import annotations

from typing import TYPE_CHECKING

from ask_sdk_core.dispatch_components import AbstractRequestHandler
from ask_sdk_core.utils import is_intent_name

from charon.logging import StructuredLogger
from charon.metrics import emit_session_error

if TYPE_CHECKING:
    from ask_sdk_core.handler_input import HandlerInput
    from ask_sdk_model import Response

_FALLBACK_SPEECH = (
    "I didn't understand that. "
    "You can say something like, ask Charon for the next ferry to Bainbridge."
)


class FallbackIntentHandler(AbstractRequestHandler):
    """Handle AMAZON.FallbackIntent — unrecognized input."""

    def can_handle(self, handler_input: HandlerInput) -> bool:
        """Match AMAZON.FallbackIntent events."""
        return is_intent_name("AMAZON.FallbackIntent")(handler_input)

    def handle(self, handler_input: HandlerInput) -> Response:
        """Deliver spoken error and end session."""
        session_id = handler_input.request_envelope.session.session_id
        slog = StructuredLogger(session_id)
        emit_session_error("FallbackIntent")

        slog.log_session_outcome("error", error_type="FallbackIntent")

        return (
            handler_input.response_builder.speak(_FALLBACK_SPEECH)
            .set_should_end_session(True)
            .response
        )
