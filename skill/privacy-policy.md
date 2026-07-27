# Charon Privacy Policy

**Last Updated**: 2026-03-01

## Overview

Charon is a voice-only Alexa skill that provides Washington State Ferries departure times. This privacy policy describes how Charon handles user data.

## Data Collection

Charon collects and processes the following data during each session:

### Device Location (GPS)
- **Purpose**: To infer your nearest WSF ferry terminal for departure time queries.
- **Retention**: GPS coordinates are used only for the duration of the single origin-resolution operation within your current session. They are never stored, logged, or transmitted beyond this purpose.
- **Opt-out**: If you do not grant Charon location permission, you will be prompted to state your departure terminal by name.

### Voice Input
- **Purpose**: To identify your requested destination terminal.
- **Retention**: Voice input is processed by Amazon's Alexa service for speech-to-text conversion. Charon does not store, log, or retain any voice recordings or transcriptions.

## Data We Do NOT Collect

- No user accounts or profiles
- No persistent session history
- No GPS location history
- No voice recordings
- No personally identifiable information (PII)
- No device identifiers beyond the current session

## Logging

Charon logs the following non-PII data to AWS CloudWatch for operational monitoring:

- Session identifiers (Alexa-generated, not traceable to users)
- Timestamps
- Resolved terminal names (official WSF terminal names only)
- Error types
- Latency measurements
- Session outcome (completed, error, cancelled)

GPS coordinates and voice input are **never** included in logs.

## Third-Party Services

- **Amazon Alexa**: Processes voice input and delivers spoken responses. Subject to Amazon's privacy policy.
- **Washington State Ferries API**: Departure time and service alert data is fetched from the public WSF API. No user data is transmitted to WSF.

## Changes to This Policy

We may update this privacy policy from time to time. The updated version will be indicated by the "Last Updated" date above.

## Contact

For questions about this privacy policy, please contact the Charon development team.
