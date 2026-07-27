"""Unit tests for ErrorHandler.

Test cases mapped to covenant test IDs:
    TC-ERROR-1: API failure produces spoken honest error
    TC-ERROR-2: Zero silent failures — all 5 error types produce spoken responses
    TC-ERROR-3: Unresolvable origin names the input
    TC-ERROR-4: Unresolvable destination names the input

Requirement traceability:
    FR-error_handling.1, FR-error_handling.2, FR-error_handling.3
    NFR-reliability.2
    US-7.1, US-7.2, US-7.3
"""

from __future__ import annotations

from charon.errors import (
    ApiUnavailable,
    CharonError,
    DestinationUnresolvable,
    ErrorResponse,
    NoRouteFound,
    OriginUnresolvable,
    UnexpectedError,
    handle_error,
)


class TestOriginUnresolvable:
    """OriginUnresolvable produces a spoken message naming the input."""

    def test_spoken_message_names_input(self):
        error = OriginUnresolvable("Olympia")
        msg = error.spoken_message()

        assert "Olympia" in msg
        assert "re-invoke" in msg.lower() or "Re-invoke" in msg

    def test_is_charon_error(self):
        error = OriginUnresolvable("test")
        assert isinstance(error, CharonError)
        assert isinstance(error, Exception)


class TestDestinationUnresolvable:
    """DestinationUnresolvable produces a spoken message naming the input."""

    def test_spoken_message_names_input(self):
        error = DestinationUnresolvable("Port Orchard")
        msg = error.spoken_message()

        assert "Port Orchard" in msg
        assert "re-invoke" in msg.lower() or "Re-invoke" in msg

    def test_distinct_from_origin_error(self):
        origin_err = OriginUnresolvable("test")
        dest_err = DestinationUnresolvable("test")

        assert type(origin_err) is not type(dest_err)


class TestApiUnavailable:
    """ApiUnavailable produces an honest "unavailable" message."""

    def test_spoken_message_is_honest(self):
        error = ApiUnavailable("timeout")
        msg = error.spoken_message()

        assert "unavailable" in msg.lower()
        assert "try again" in msg.lower()

    def test_no_fabricated_data_in_message(self):
        error = ApiUnavailable("HTTP 500")
        msg = error.spoken_message()

        assert ":" not in msg.split(".")[-1] or "time" not in msg


class TestNoRouteFound:
    """NoRouteFound names origin and destination in the message."""

    def test_spoken_message_names_terminals(self):
        error = NoRouteFound("Colman Dock", "Bremerton Terminal")
        msg = error.spoken_message()

        assert "Colman Dock" in msg
        assert "Bremerton Terminal" in msg
        assert "route" in msg.lower()


class TestUnexpectedError:
    """UnexpectedError produces a generic message."""

    def test_spoken_message_is_generic(self):
        error = UnexpectedError("stack trace details")
        msg = error.spoken_message()

        assert "something went wrong" in msg.lower()
        assert "try again" in msg.lower()
        assert "stack trace" not in msg.lower()


class TestHandleError:
    """handle_error() maps all exception types to ErrorResponse."""

    def test_origin_unresolvable_produces_response(self):
        resp = handle_error(OriginUnresolvable("test"))
        assert isinstance(resp, ErrorResponse)
        assert resp.should_end_session is True
        assert "test" in resp.speech

    def test_destination_unresolvable_produces_response(self):
        resp = handle_error(DestinationUnresolvable("Port Orchard"))
        assert resp.should_end_session is True
        assert "Port Orchard" in resp.speech

    def test_api_unavailable_produces_response(self):
        resp = handle_error(ApiUnavailable("timeout"))
        assert resp.should_end_session is True
        assert "unavailable" in resp.speech.lower()

    def test_no_route_found_produces_response(self):
        resp = handle_error(NoRouteFound("A", "B"))
        assert resp.should_end_session is True
        assert "A" in resp.speech
        assert "B" in resp.speech

    def test_unexpected_error_produces_response(self):
        resp = handle_error(UnexpectedError("details"))
        assert resp.should_end_session is True
        assert "something went wrong" in resp.speech.lower()

    def test_non_charon_exception_wrapped(self):
        """Non-CharonError exceptions produce UnexpectedError message."""
        resp = handle_error(ValueError("some internal error"))
        assert resp.should_end_session is True
        assert "something went wrong" in resp.speech.lower()

    def test_all_5_error_types_produce_distinct_messages(self):
        """TC-ERROR-2: All 5 error types produce distinct spoken messages."""
        errors = [
            OriginUnresolvable("test_origin"),
            DestinationUnresolvable("test_dest"),
            ApiUnavailable("timeout"),
            NoRouteFound("A", "B"),
            UnexpectedError("details"),
        ]

        messages = [handle_error(e).speech for e in errors]

        assert len(set(messages)) == 5, "All 5 error types must produce distinct messages"

        for msg in messages:
            assert len(msg) > 0, "No empty spoken messages allowed"
            assert msg.strip() == msg, "No leading/trailing whitespace"

    def test_every_error_ends_session(self):
        """Every error response has shouldEndSession=True."""
        errors = [
            OriginUnresolvable("x"),
            DestinationUnresolvable("x"),
            ApiUnavailable(),
            NoRouteFound("A", "B"),
            UnexpectedError(),
        ]

        for error in errors:
            resp = handle_error(error)
            assert resp.should_end_session is True, (
                f"{type(error).__name__} did not set should_end_session=True"
            )
