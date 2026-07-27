"""Unit tests for SessionController.

Test cases mapped to covenant test IDs:
    TC-SESSION-1: Session ends immediately after readout (shouldEndSession=true)
    TC-SESSION-2: Canonical flow order enforced
    TC-SESSION-3: No follow-up prompts or re-engagement

Requirement traceability:
    FR-session.1, FR-session.2, FR-session.3
    US-6.1, US-6.2, US-6.3
"""

from __future__ import annotations

from charon.session import SessionController, SessionPhase


class TestCanonicalFlowOrder:
    """TC-SESSION-2: Canonical flow order enforced."""

    def test_initial_phase_is_origin(self):
        """Session starts in ORIGIN phase."""
        controller = SessionController()
        assert controller.phase == SessionPhase.ORIGIN

    def test_advance_through_canonical_flow(self):
        """Flow progresses: ORIGIN -> DESTINATION -> READOUT -> END."""
        controller = SessionController()

        assert controller.phase == SessionPhase.ORIGIN
        assert controller.is_expecting_origin() is True

        controller.advance_to_destination()
        assert controller.phase == SessionPhase.DESTINATION
        assert controller.is_expecting_destination() is True

        controller.advance_to_readout()
        assert controller.phase == SessionPhase.READOUT

        controller.deliver_readout("Test readout text")
        assert controller.phase == SessionPhase.END
        assert controller.is_ended() is True

    def test_error_at_any_phase_goes_to_end(self):
        """Error delivery moves to END regardless of current phase."""
        for initial_phase in ["origin", "destination"]:
            controller = SessionController()
            if initial_phase == "destination":
                controller.advance_to_destination()

            controller.deliver_error("Test error")
            assert controller.phase == SessionPhase.END


class TestShouldEndSession:
    """TC-SESSION-1: shouldEndSession flags correct on all responses."""

    def test_readout_ends_session(self):
        """Readout response has shouldEndSession=True."""
        controller = SessionController()
        response = controller.deliver_readout("Heading to Bremerton. Next ferries...")

        assert response.should_end_session is True

    def test_error_ends_session(self):
        """Error response has shouldEndSession=True."""
        controller = SessionController()
        response = controller.deliver_error("Something went wrong.")

        assert response.should_end_session is True

    def test_destination_prompt_keeps_session_open(self):
        """Destination prompt has shouldEndSession=False."""
        controller = SessionController()
        response = controller.prompt_for_destination()

        assert response.should_end_session is False

    def test_origin_prompt_keeps_session_open(self):
        """Origin prompt has shouldEndSession=False."""
        controller = SessionController()
        response = controller.prompt_for_origin()

        assert response.should_end_session is False


class TestNoFollowUpPrompts:
    """TC-SESSION-3: No follow-up or re-engagement after readout."""

    def test_readout_has_no_reprompt(self):
        """Readout response carries no reprompt text."""
        controller = SessionController()
        response = controller.deliver_readout("Test readout")

        assert response.reprompt is None

    def test_readout_no_follow_up_questions(self):
        """Readout speech does not contain follow-up questions."""
        controller = SessionController()
        response = controller.deliver_readout(
            "Heading to Bremerton. Next ferries are 2:15 PM on time, "
            "3:00 PM on time, 3:45 PM on time."
        )

        follow_up_phrases = [
            "would you like",
            "anything else",
            "can i help",
            "another question",
            "what else",
        ]
        speech_lower = response.speech.lower()
        for phrase in follow_up_phrases:
            assert phrase not in speech_lower, f"Follow-up phrase found in readout: '{phrase}'"

    def test_error_has_no_reprompt(self):
        """Error response carries no reprompt text."""
        controller = SessionController()
        response = controller.deliver_error("Test error")

        assert response.reprompt is None


class TestPromptResponses:
    """Prompt responses carry correct speech text."""

    def test_destination_prompt_speech(self):
        """Destination prompt asks where user is headed."""
        controller = SessionController()
        response = controller.prompt_for_destination()

        assert "headed" in response.speech.lower()
        assert response.reprompt is not None

    def test_origin_prompt_speech(self):
        """Origin prompt asks for departure terminal."""
        controller = SessionController()
        response = controller.prompt_for_origin()

        assert "departing" in response.speech.lower() or "terminal" in response.speech.lower()
        assert response.reprompt is not None

    def test_prompts_advance_phase(self):
        """Prompts transition to the expected phase."""
        controller = SessionController()

        controller.prompt_for_origin()
        assert controller.phase == SessionPhase.ORIGIN

        controller.prompt_for_destination()
        assert controller.phase == SessionPhase.DESTINATION


class TestSessionPhaseChecks:
    """Phase inspection methods."""

    def test_is_expecting_origin_initially(self):
        controller = SessionController()
        assert controller.is_expecting_origin() is True
        assert controller.is_expecting_destination() is False
        assert controller.is_ended() is False

    def test_is_expecting_destination_after_advance(self):
        controller = SessionController()
        controller.advance_to_destination()
        assert controller.is_expecting_origin() is False
        assert controller.is_expecting_destination() is True
        assert controller.is_ended() is False

    def test_is_ended_after_readout(self):
        controller = SessionController()
        controller.deliver_readout("test")
        assert controller.is_expecting_origin() is False
        assert controller.is_expecting_destination() is False
        assert controller.is_ended() is True


class TestReInvocationRequired:
    """FR-session.3, US-6.3: Re-invocation required for new query.

    After session ends, the controller is in END state. A new query
    requires a new SessionController instance (new invocation).
    """

    def test_new_controller_starts_fresh(self):
        """Each new SessionController starts at ORIGIN — simulates re-invocation."""
        controller1 = SessionController()
        controller1.deliver_readout("First session readout")
        assert controller1.is_ended() is True

        controller2 = SessionController()
        assert controller2.phase == SessionPhase.ORIGIN
        assert controller2.is_ended() is False
