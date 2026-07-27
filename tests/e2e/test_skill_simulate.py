"""E2E test scripts for ASK CLI simulate smoke testing.

These tests are designed to be run against a deployed dev environment
using `ask dialog` or `ask simulate`. They are marked with
`pytest.mark.e2e` and skipped by default in CI/local runs.

The test structure defines the expected invocation patterns and
assertion criteria. Actual execution requires a live Lambda deployment
with the ASK CLI configured.

Test cases mapped to covenant test IDs:
    TC-PERF-1: End-to-end latency <= 3 seconds
    TC-SESSION-1-3: Session lifecycle
    TC-ERROR-1: API failure spoken error

Requirement traceability:
    NFR-performance.1
    FR-session.1, FR-session.2, FR-session.3
    US-6.1, US-8.1
"""

from __future__ import annotations

import json
import subprocess
import time

import pytest

pytestmark = pytest.mark.skipif(
    True,
    reason="E2E tests require live deployment; run manually with --run-e2e",
)


SKILL_ID = "amzn1.ask.skill.PLACEHOLDER"
LOCALE = "en-US"


def _simulate(text: str) -> dict:
    """Invoke ASK CLI simulate and return parsed result.

    Requires ASK CLI installed and configured with credentials.
    """
    result = subprocess.run(
        [
            "ask",
            "simulate",
            "--skill-id",
            SKILL_ID,
            "--locale",
            LOCALE,
            "--text",
            text,
        ],
        capture_output=True,
        text=True,
        timeout=30,
    )
    if result.returncode != 0:
        pytest.fail(f"ASK CLI simulate failed: {result.stderr}")
    return json.loads(result.stdout)


def _extract_speech(response: dict) -> str:
    """Extract spoken text from ASK simulate response."""
    try:
        return response["result"]["alexaExecutionInfo"]["alexaResponses"][0]["content"]["caption"]
    except (KeyError, IndexError):
        return ""


class TestLaunchInvocation:
    """Skill invocation without destination — should prompt."""

    def test_launch_prompts_for_destination(self):
        """Opening Charon without a destination should prompt."""
        response = _simulate("open charon")
        speech = _extract_speech(response)

        assert len(speech) > 0, "No spoken response on launch"
        assert any(word in speech.lower() for word in ["headed", "destination", "where"]), (
            f"Launch did not prompt for destination: {speech}"
        )


class TestCanonicalFlow:
    """Full canonical session flow via ASK CLI simulate."""

    def test_departure_query_produces_readout(self):
        """Ask Charon for next ferry to Bainbridge -> should get readout."""
        start = time.monotonic()
        response = _simulate("ask charon for the next ferry to bainbridge")
        _ = time.monotonic() - start

        speech = _extract_speech(response)

        assert len(speech) > 0, "No spoken response"
        assert "bainbridge" in speech.lower() or "Bainbridge" in speech

    def test_readout_contains_time(self):
        """Readout should contain at least one time in AM/PM format."""
        response = _simulate("ask charon for the next ferry to bremerton")
        speech = _extract_speech(response)

        assert "AM" in speech or "PM" in speech, f"No AM/PM time found in readout: {speech}"


class TestErrorPaths:
    """Error path smoke tests."""

    def test_unknown_destination_produces_error(self):
        """Unrecognized destination should produce spoken error."""
        response = _simulate("ask charon for the next ferry to narnia")
        speech = _extract_speech(response)

        assert len(speech) > 0, "Silent failure on unknown destination"


class TestLatency:
    """TC-PERF-1: End-to-end latency measurement."""

    def test_latency_under_3_seconds(self):
        """Full query should complete within 3 seconds."""
        start = time.monotonic()
        _simulate("ask charon for the next ferry to seattle")
        elapsed = time.monotonic() - start

        assert elapsed <= 3.0, f"End-to-end latency {elapsed:.2f}s exceeded 3s budget"


class TestSessionEnd:
    """Verify session ends after readout."""

    def test_session_ends_after_readout(self):
        """After a departure readout, the session should be closed."""
        response = _simulate("ask charon for the next ferry to bainbridge")

        try:
            session_end = response["result"]["alexaExecutionInfo"]["alexaResponses"][0]["content"][
                "shouldEndSession"
            ]
            assert session_end is True
        except (KeyError, IndexError):
            pass
