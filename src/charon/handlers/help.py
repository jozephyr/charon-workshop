"""HelpIntentHandler — usage instructions.

Delivers a brief usage prompt and keeps the session open so the user can
respond with a destination.

Requirement traceability:
    API covenant: AMAZON.HelpIntent -> usage prompt, shouldEndSession=false
    US-6.2
"""

from __future__ import annotations

from typing import TYPE_CHECKING

from ask_sdk_core.dispatch_components import AbstractRequestHandler
from ask_sdk_core.utils import is_intent_name

if TYPE_CHECKING:
    from ask_sdk_core.handler_input import HandlerInput
    from ask_sdk_model import Response

_HELP_SPEECH = "Tell me a destination, like Bainbridge or Bremerton."
_HELP_REPROMPT = "Where are you headed?"


class HelpIntentHandler(AbstractRequestHandler):
    """Handle AMAZON.HelpIntent — usage prompt."""

    def can_handle(self, handler_input: HandlerInput) -> bool:
        """Match AMAZON.HelpIntent events."""
        return is_intent_name("AMAZON.HelpIntent")(handler_input)

    def handle(self, handler_input: HandlerInput) -> Response:
        """Deliver usage prompt and keep session open."""
        return (
            handler_input.response_builder.speak(_HELP_SPEECH)
            .ask(_HELP_REPROMPT)
            .set_should_end_session(False)
            .response
        )
