"""LaunchRequestHandler — skill invocation without destination.

Extracts Geolocation data from the Alexa request context and invokes
OriginResolver. If origin is resolved from GPS, prompts for destination.
If GPS is unavailable or no terminal is within range, prompts for origin.

Requirement traceability:
    FR-origin.1 (infer from GPS), FR-origin.2 (prompt when not near)
    FR-session.2 (canonical flow order)
    API-ALEXA-1 (LaunchRequest handler)
    US-1.1, US-1.2, US-6.2
"""

from __future__ import annotations

import time
from typing import TYPE_CHECKING

from ask_sdk_core.dispatch_components import AbstractRequestHandler
from ask_sdk_core.utils import is_request_type

from charon.logging import StructuredLogger
from charon.metrics import emit_origin_resolution_latency
from charon.resolvers.origin import OriginResolver
from charon.session import SessionController

if TYPE_CHECKING:
    from ask_sdk_core.handler_input import HandlerInput
    from ask_sdk_model import Response


class LaunchRequestHandler(AbstractRequestHandler):
    """Handle skill launch (invocation without destination).

    Attempts GPS-based origin resolution, then prompts for destination
    or origin depending on the result.
    """

    def can_handle(self, handler_input: HandlerInput) -> bool:
        """Match LaunchRequest events."""
        return is_request_type("LaunchRequest")(handler_input)

    def handle(self, handler_input: HandlerInput) -> Response:
        """Execute origin resolution and prompt appropriately."""
        session_id = handler_input.request_envelope.session.session_id
        slog = StructuredLogger(session_id)
        controller = SessionController()

        request_envelope = handler_input.request_envelope.to_dict()
        resolver = OriginResolver()

        start = time.monotonic()
        origin_result = resolver.resolve_from_request(request_envelope)
        origin_ms = (time.monotonic() - start) * 1000
        emit_origin_resolution_latency(origin_ms)

        attrs = handler_input.attributes_manager.session_attributes
        attrs["_session_controller_phase"] = "origin"

        if origin_result.resolved and origin_result.terminal:
            attrs["origin_terminal_id"] = origin_result.terminal.terminal_id
            attrs["origin_terminal_name"] = origin_result.terminal.name
            attrs["_session_controller_phase"] = "destination"

            slog.log_phase(
                "origin",
                origin_terminal=origin_result.terminal.name,
                latency_ms=origin_ms,
            )

            response = controller.prompt_for_destination()
            return (
                handler_input.response_builder.speak(response.speech)
                .ask(response.reprompt or response.speech)
                .set_should_end_session(response.should_end_session)
                .response
            )

        slog.log_phase("origin", latency_ms=origin_ms)
        response = controller.prompt_for_origin()
        return (
            handler_input.response_builder.speak(response.speech)
            .ask(response.reprompt or response.speech)
            .set_should_end_session(response.should_end_session)
            .response
        )
