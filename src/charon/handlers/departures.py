"""GetDeparturesIntentHandler — primary intent for departure time queries.

Extracts the destination slot, resolves it via DestinationResolver, fetches
departures via WSFOperator, builds the spoken readout, and returns with
shouldEndSession=true. Handles next-day continuation when 0 departures
remain today.

This handler also handles the case where the user was prompted for their
origin terminal and responds with a terminal name via the destination slot
(Alexa reuses the same intent for follow-up responses).

Requirement traceability:
    FR-origin.1, FR-destination.1, FR-wsf_api.1, FR-departure_readout.1
    FR-session.1, FR-session.2
    API-ALEXA-2 (GetDeparturesIntent handler)
    US-1.1, US-2.1, US-3.1, US-4.1, US-6.1, US-6.2
"""

from __future__ import annotations

import os
import time
from datetime import UTC, datetime, timedelta
from typing import TYPE_CHECKING, Any

from ask_sdk_core.dispatch_components import AbstractRequestHandler
from ask_sdk_core.utils import is_intent_name

from charon.errors import CharonError, DestinationUnresolvable, OriginUnresolvable
from charon.logging import StructuredLogger
from charon.metrics import (
    emit_destination_resolution_latency,
    emit_origin_resolution_latency,
    emit_session_completion,
    emit_session_error,
    emit_session_latency,
    emit_wsf_api_fetch_latency,
)
from charon.operators.wsf import WSFOperator
from charon.readout import build_readout
from charon.resolvers.destination import DestinationResolver
from charon.resolvers.origin import OriginResolver
from charon.session import SessionController

if TYPE_CHECKING:
    from ask_sdk_core.handler_input import HandlerInput
    from ask_sdk_model import Response


class GetDeparturesIntentHandler(AbstractRequestHandler):
    """Handle GetDeparturesIntent — the canonical departure query flow.

    Executes: origin resolution -> destination resolution -> WSF API fetch ->
    departure readout -> session end.
    """

    def can_handle(self, handler_input: HandlerInput) -> bool:
        """Match GetDeparturesIntent events."""
        return is_intent_name("GetDeparturesIntent")(handler_input)

    def handle(self, handler_input: HandlerInput) -> Response:
        """Execute the full canonical session flow."""
        session_start = time.monotonic()
        session_id = handler_input.request_envelope.session.session_id
        slog = StructuredLogger(session_id)
        controller = SessionController()
        attrs = handler_input.attributes_manager.session_attributes

        destination_slot = _extract_slot(handler_input, "destination")

        try:
            origin_name, origin_id = self._resolve_origin(handler_input, attrs, slog)

            if origin_name is None:
                return self._handle_origin_prompt_with_input(
                    handler_input, attrs, slog, controller, destination_slot
                )

            controller.advance_to_destination()

            dest_name, dest_id = self._resolve_destination(destination_slot, slog)

            controller.advance_to_readout()
            assert origin_id is not None  # noqa: S101
            readout_text = self._fetch_and_build_readout(origin_id, dest_id, dest_name, slog)

            session_ms = (time.monotonic() - session_start) * 1000
            emit_session_latency(session_ms)
            emit_session_completion()

            slog.log_session_outcome(
                "completed",
                origin_terminal=origin_name,
                destination_terminal=dest_name,
            )

            result = controller.deliver_readout(readout_text)
            return (
                handler_input.response_builder.speak(result.speech)
                .set_should_end_session(True)
                .response
            )

        except CharonError as err:
            session_ms = (time.monotonic() - session_start) * 1000
            emit_session_latency(session_ms)
            emit_session_error(type(err).__name__)

            slog.log_session_outcome(
                "error",
                error_type=type(err).__name__,
            )

            result = controller.deliver_error(err.spoken_message())
            return (
                handler_input.response_builder.speak(result.speech)
                .set_should_end_session(True)
                .response
            )

    def _resolve_origin(
        self,
        handler_input: HandlerInput,
        attrs: dict[str, Any],
        slog: StructuredLogger,
    ) -> tuple[str | None, int | None]:
        """Resolve origin from session attributes or GPS.

        Returns:
            (terminal_name, terminal_id) if resolved, (None, None) if prompt needed.
        """
        if "origin_terminal_id" in attrs:
            return attrs["origin_terminal_name"], attrs["origin_terminal_id"]

        request_envelope = handler_input.request_envelope.to_dict()
        resolver = OriginResolver()

        start = time.monotonic()
        origin_result = resolver.resolve_from_request(request_envelope)
        origin_ms = (time.monotonic() - start) * 1000
        emit_origin_resolution_latency(origin_ms)

        if origin_result.resolved and origin_result.terminal:
            slog.log_phase(
                "origin",
                origin_terminal=origin_result.terminal.name,
                latency_ms=origin_ms,
            )
            attrs["origin_terminal_id"] = origin_result.terminal.terminal_id
            attrs["origin_terminal_name"] = origin_result.terminal.name
            return origin_result.terminal.name, origin_result.terminal.terminal_id

        slog.log_phase("origin", latency_ms=origin_ms)
        return None, None

    def _handle_origin_prompt_with_input(
        self,
        handler_input: HandlerInput,
        attrs: dict[str, Any],
        slog: StructuredLogger,
        controller: SessionController,
        spoken_input: str | None,
    ) -> Response:
        """Handle the case where origin prompt was needed but user gave destination slot.

        If we're in the origin-prompting phase and the user speaks a terminal name,
        try to resolve it as the origin. If the session was just opened and we need
        to prompt for origin, do so.
        """
        phase = attrs.get("_session_controller_phase", "origin")

        if phase == "origin" and spoken_input:
            resolver = OriginResolver()
            start = time.monotonic()
            result = resolver.resolve_from_name(spoken_input)
            origin_ms = (time.monotonic() - start) * 1000
            emit_origin_resolution_latency(origin_ms)

            if result.resolved and result.terminal:
                attrs["origin_terminal_id"] = result.terminal.terminal_id
                attrs["origin_terminal_name"] = result.terminal.name
                attrs["_session_controller_phase"] = "destination"

                slog.log_phase(
                    "origin",
                    origin_terminal=result.terminal.name,
                    latency_ms=origin_ms,
                )

                response = controller.prompt_for_destination()
                return (
                    handler_input.response_builder.speak(response.speech)
                    .ask(response.reprompt or response.speech)
                    .set_should_end_session(False)
                    .response
                )

            raise OriginUnresolvable(spoken_input)

        response = controller.prompt_for_origin()
        attrs["_session_controller_phase"] = "origin"
        return (
            handler_input.response_builder.speak(response.speech)
            .ask(response.reprompt or response.speech)
            .set_should_end_session(False)
            .response
        )

    def _resolve_destination(
        self,
        spoken_input: str | None,
        slog: StructuredLogger,
    ) -> tuple[str, int]:
        """Resolve destination from spoken input.

        Returns:
            (terminal_name, terminal_id).

        Raises:
            DestinationUnresolvable: On low confidence or no match.
        """
        if not spoken_input:
            raise DestinationUnresolvable("")

        resolver = DestinationResolver()
        start = time.monotonic()
        result = resolver.resolve(spoken_input)
        dest_ms = (time.monotonic() - start) * 1000
        emit_destination_resolution_latency(dest_ms)

        slog.log_phase(
            "destination",
            destination_terminal=result.terminal_name,
            latency_ms=dest_ms,
        )

        return result.terminal_name, result.terminal_id

    def _fetch_and_build_readout(
        self,
        origin_id: int,
        destination_id: int,
        destination_name: str,
        slog: StructuredLogger,
    ) -> str:
        """Fetch departures from WSF API and build spoken readout.

        Handles next-day continuation when 0 departures remain today.

        Returns:
            Plain-text spoken readout string.
        """
        operator = WSFOperator(
            api_base_url=os.environ.get("WSF_API_BASE_URL", "https://www.wsdot.wa.gov/ferries/api"),
            api_access_code=os.environ.get("WSF_API_KEY", ""),
        )

        start = time.monotonic()
        today_result = operator.get_departures(origin_id, destination_id)
        api_ms = (time.monotonic() - start) * 1000
        emit_wsf_api_fetch_latency(api_ms)

        slog.log_phase("readout", latency_ms=api_ms)

        tomorrow_departures = None
        if len(today_result.departures) == 0:
            tomorrow_str = (datetime.now(tz=UTC) + timedelta(days=1)).strftime("%Y-%m-%d")
            tomorrow_departures = operator.get_departures_for_date(
                tomorrow_str, origin_id, destination_id
            )

        return build_readout(destination_name, today_result, tomorrow_departures)


def _extract_slot(handler_input: HandlerInput, slot_name: str) -> str | None:
    """Safely extract a slot value from the current intent.

    Args:
        handler_input: The ASK SDK handler input.
        slot_name: Name of the slot to extract.

    Returns:
        The slot value string, or None if not present.
    """
    try:
        slots = handler_input.request_envelope.request.intent.slots
        if slots and slot_name in slots:
            slot = slots[slot_name]
            if slot and slot.value:
                return slot.value
    except AttributeError:
        pass
    return None
