"""Lambda entry point for the Charon Alexa skill.

Registers all intent handlers with the ASK SDK SkillBuilder and exposes
the Lambda handler function. Alexa SDK validates request signatures
automatically via SkillBuilder (SEC-INPUT-001).

Handler registration order matters — ASK SDK evaluates can_handle()
sequentially and dispatches to the first match.

Requirement traceability:
    SEC-INPUT-001 (Alexa SDK request signature validation)
    FR-error_handling.2, NFR-reliability.2 (global exception handler)
    US-7.2 (zero silent failures)
"""

from __future__ import annotations

import logging
from typing import TYPE_CHECKING

from ask_sdk_core.skill_builder import SkillBuilder

from charon.errors import CharonError
from charon.handlers.cancel_stop import CancelStopIntentHandler
from charon.handlers.departures import GetDeparturesIntentHandler
from charon.handlers.fallback import FallbackIntentHandler
from charon.handlers.help import HelpIntentHandler
from charon.handlers.launch import LaunchRequestHandler
from charon.handlers.session_ended import SessionEndedRequestHandler
from charon.logging import StructuredLogger
from charon.metrics import emit_session_error

if TYPE_CHECKING:
    from ask_sdk_core.handler_input import HandlerInput
    from ask_sdk_model import Response

logger = logging.getLogger(__name__)
logger.setLevel(logging.INFO)

sb = SkillBuilder()

sb.add_request_handler(LaunchRequestHandler())
sb.add_request_handler(GetDeparturesIntentHandler())
sb.add_request_handler(HelpIntentHandler())
sb.add_request_handler(CancelStopIntentHandler())
sb.add_request_handler(FallbackIntentHandler())
sb.add_request_handler(SessionEndedRequestHandler())


@sb.exception_handler(can_handle_func=lambda handler_input, exception: True)
def global_exception_handler(handler_input: HandlerInput, exception: Exception) -> Response:
    """Catch-all exception handler ensuring zero silent failures.

    Maps CharonError subclasses to their spoken messages. All other exceptions
    produce the generic UnexpectedError message. Every error ends the session.

    Maps to FR-error_handling.2 / US-7.2 / NFR-reliability.2.
    """
    logger.error("Unhandled exception: %s", exception, exc_info=True)

    error_type = type(exception).__name__
    emit_session_error(error_type)

    try:
        session_id = handler_input.request_envelope.session.session_id
        slog = StructuredLogger(session_id)
        slog.log_session_outcome("error", error_type=error_type)
    except Exception:
        pass

    if isinstance(exception, CharonError):
        speech = exception.spoken_message()
    else:
        speech = "Something went wrong. Please try again."

    return handler_input.response_builder.speak(speech).set_should_end_session(True).response


handler = sb.lambda_handler()
