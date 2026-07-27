"""SessionEndedRequestHandler — platform-initiated session end.

Logs the session outcome to CloudWatch. No spoken response is possible
when the Alexa platform ends the session (Alexa constraint).

Requirement traceability:
    FR-session.1 (session end)
    API-ALEXA-4 (SessionEndedRequest handler)
    US-6.1
"""

from __future__ import annotations

from typing import TYPE_CHECKING

from ask_sdk_core.dispatch_components import AbstractRequestHandler
from ask_sdk_core.utils import is_request_type

from charon.logging import StructuredLogger

if TYPE_CHECKING:
    from ask_sdk_core.handler_input import HandlerInput
    from ask_sdk_model import Response


class SessionEndedRequestHandler(AbstractRequestHandler):
    """Handle SessionEndedRequest — log outcome, no response.

    Alexa does not permit a spoken response to SessionEndedRequest.
    This handler logs the session outcome for monitoring and returns
    an empty response.
    """

    def can_handle(self, handler_input: HandlerInput) -> bool:
        """Match SessionEndedRequest events."""
        return is_request_type("SessionEndedRequest")(handler_input)

    def handle(self, handler_input: HandlerInput) -> Response:
        """Log session end and return empty response."""
        session_id = handler_input.request_envelope.session.session_id
        slog = StructuredLogger(session_id)

        reason = "unknown"
        try:
            request = handler_input.request_envelope.request
            if hasattr(request, "reason"):
                reason = str(request.reason)
        except AttributeError:
            pass

        slog.log_session_outcome("ended", error_type=reason if reason != "USER_INITIATED" else None)

        return handler_input.response_builder.response
