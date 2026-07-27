"""CancelStopIntentHandler — clean session end on cancel or stop.

Handles both AMAZON.CancelIntent and AMAZON.StopIntent. Ends the session
cleanly with no spoken output beyond a brief farewell.

Requirement traceability:
    API covenant: AMAZON.CancelIntent + AMAZON.StopIntent -> session end
    FR-session.1 (end session)
    US-6.1
"""

from __future__ import annotations

from typing import TYPE_CHECKING

from ask_sdk_core.dispatch_components import AbstractRequestHandler
from ask_sdk_core.utils import is_intent_name

from charon.logging import StructuredLogger

if TYPE_CHECKING:
    from ask_sdk_core.handler_input import HandlerInput
    from ask_sdk_model import Response


class CancelStopIntentHandler(AbstractRequestHandler):
    """Handle AMAZON.CancelIntent and AMAZON.StopIntent — clean session end."""

    def can_handle(self, handler_input: HandlerInput) -> bool:
        """Match cancel or stop intents."""
        return is_intent_name("AMAZON.CancelIntent")(handler_input) or is_intent_name(
            "AMAZON.StopIntent"
        )(handler_input)

    def handle(self, handler_input: HandlerInput) -> Response:
        """End the session cleanly."""
        session_id = handler_input.request_envelope.session.session_id
        slog = StructuredLogger(session_id)
        slog.log_session_outcome("cancelled")

        return handler_input.response_builder.set_should_end_session(True).response
