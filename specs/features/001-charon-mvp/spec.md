# Feature: Charon MVP

**Feature ID**: 001  
**Status**: Draft  
**Owner**: Charon Product Team  
**Created**: 2026-03-01  
**Target Release**: Phase 1 (2026-03-02 → 2026-04-13)

---

## Overview

Charon is a voice-driven Alexa skill that gives ferry-dependent Washington State residents instant access to upcoming WSF departure times. The MVP delivers the complete canonical session flow: the user invokes, states a destination, hears up to 3 upcoming departures with inline service alerts, and the session ends. One Lambda function, one S3 config bucket, one CloudWatch namespace. No API Gateway, no database, no user accounts.

This spec covers all Phase 1 roadmap items (RI-1 through RI-19) and the extensibility pattern (RI-28), distilling requirements from 12 covenants into an implementation-ready document.

### Goals

- **Zero-friction voice access**: Eliminate device friction -- invoke, state destination, hear departures, done
- **Sub-3-second end-to-end latency**: From invocation to first spoken word under normal conditions (NFR-performance.1)
- **Zero fabricated schedule data**: Live API fetch on every query; never cache, estimate, or hallucinate departure times (NFR-accuracy.1)
- **Honest error handling on all failures**: Every failure produces a spoken error message; zero silent failures (NFR-reliability.2)

### Non-Goals

- Support for ferry operators other than Washington State Ferries
- Ticket purchasing or reservation integration
- Push notifications or proactive departure alerts
- Custom SSML voice formatting
- Multi-leg or connecting route queries
- Non-departure transit information (traffic, parking, vessel capacity)
- Session length optimization or re-engagement prompts

---

## User Stories

### EP-1: Origin Terminal Resolution

| Story ID | Title | Priority | Status |
|----------|-------|----------|--------|
| US-1.1 | Infer origin terminal from device GPS | Must Have | Planned |
| US-1.2 | Prompt user for origin when device is not near a terminal | Must Have | Planned |
| US-1.3 | Maintain proximity radius thresholds for all WSF terminals | Must Have | Planned |

**Key Behaviors**:
- Geolocation interface provides real-time GPS on mobile/Echo Auto devices; stationary devices fall through to explicit prompt (see research.md Area 2)
- GPS discarded after resolution -- never persisted, never logged (NFR-privacy.1)
- When multiple terminals within radius, select nearest by distance
- Resolved origin terminal name stated aloud before departure readout

### EP-2: Destination Terminal Resolution

| Story ID | Title | Priority | Status |
|----------|-------|----------|--------|
| US-2.1 | Silently resolve high-confidence destination inputs | Must Have | Planned |
| US-2.2 | Return named error on low-confidence destination resolution | Must Have | Planned |
| US-2.3 | Maintain colloquial name mapping for common destinations | Must Have | Planned |

**Key Behaviors**:
- Two-tier matching: exact dictionary lookup from `colloquial-names.json`, then `rapidfuzz` fuzzy fallback
- Confidence threshold ≥85 for silent resolution; below triggers named error
- `AMAZON.SearchQuery` slot captures free-form spoken destination text
- 17 terminals with ~25+ colloquial variants (full vocabulary in experience covenant)

### EP-3: WSF API Integration

| Story ID | Title | Priority | Status |
|----------|-------|----------|--------|
| US-3.1 | Fetch live departure times on every query | Must Have | Planned |
| US-3.2 | Support all active WSF routes at launch | Must Have | Planned |
| US-3.3 | Fetch service alert data alongside departure times | Must Have | Planned |
| US-3.4 | Enforce API timeout and trigger honest error on timeout | Must Have | Planned |

**Key Behaviors**:
- Primary endpoint: `/Schedule/rest/scheduletoday/{DepartingTerminalID}/{ArrivingTerminalID}/true` (only remaining times)
- Next-day continuation: `/Schedule/rest/schedule/{TripDate}/{DepartingTerminalID}/{ArrivingTerminalID}`
- Alerts: `/Schedule/rest/alerts` (filter by route client-side)
- Hard timeout: ~1500ms; no retry (retry blows latency budget)
- Alert failure is non-fatal: proceed with departures, omit alert status (partial success contract)

### EP-4: Departure Readout

| Story ID | Title | Priority | Status |
|----------|-------|----------|--------|
| US-4.1 | State resolved destination terminal before reading departures | Must Have | Planned |
| US-4.2 | Read up to 3 upcoming departures per query | Must Have | Planned |
| US-4.3 | Read departure times in 12-hour AM/PM natural spoken format | Must Have | Planned |
| US-4.4 | Use Alexa default TTS without custom SSML | Must Have | Planned |

**Key Behaviors**:
- Pattern: "Heading to {Terminal}. Next ferries are {time} {status}, {time} {status}, {time} {status}."
- ≥3 today → read exactly 3; 1-2 today → read remaining, stop; 0 today → continue into next day until 3 read
- All times in 12-hour AM/PM format ("2:15 PM", not "14:15")
- Plain text output only; no SSML markup

### EP-5: Service Alert Integration

| Story ID | Title | Priority | Status |
|----------|-------|----------|--------|
| US-5.1 | Integrate service alerts inline with every affected departure | Must Have | Planned |
| US-5.2 | Always surface cancellations and significant delays | Must Have | Planned |
| US-5.3 | Read unaffected departures as "on time" | Should Have | Planned |

**Key Behaviors**:
- Every affected departure carries its alert inline: "2:15 PM delayed 30 minutes"
- Cancellations: "{time} cancelled"
- Delays >15 minutes: always surfaced
- Unaffected: "{time} on time" -- silence never implies normalcy

### EP-6: Session Lifecycle Management

| Story ID | Title | Priority | Status |
|----------|-------|----------|--------|
| US-6.1 | End session immediately after departure readout | Must Have | Planned |
| US-6.2 | Enforce canonical session flow order | Must Have | Planned |
| US-6.3 | Require re-invocation for new queries | Must Have | Planned |

**Key Behaviors**:
- Canonical flow: Origin Resolution → Destination Resolution → Departure Readout → Session End
- `shouldEndSession=true` on every final response
- No follow-up window, no suggestions, no re-engagement prompts

### EP-7: Error Handling & Honest Failure

| Story ID | Title | Priority | Status |
|----------|-------|----------|--------|
| US-7.1 | Return honest error message on WSF API failure | Must Have | Planned |
| US-7.2 | Prevent silent failures | Must Have | Planned |
| US-7.3 | Return named error on unresolvable explicit origin input | Must Have | Planned |

**Error Response Patterns**:

| Error Type | Spoken Response | Trigger |
|------------|----------------|---------|
| OriginUnresolvable | "I couldn't find a terminal matching \"{input}\". Please re-invoke Charon and try the official WSF terminal name." | OriginResolver no match |
| DestinationUnresolvable | "I couldn't find a terminal matching \"{input}\". Please re-invoke Charon and try the official WSF terminal name." | Confidence below threshold |
| ApiUnavailable | "Ferry schedule unavailable. Try again in a moment." | WSF API timeout or HTTP error |
| NoRouteFound | "I couldn't find a ferry route from {origin} to {destination}." | WSF API returns no valid route |
| UnexpectedError | "Something went wrong. Please try again." | Unhandled exception |

### EP-8: Performance & Reliability

| Story ID | Title | Priority | Status |
|----------|-------|----------|--------|
| US-8.1 | Achieve sub-3-second end-to-end response time | Must Have | Planned |
| US-8.2 | Achieve session completion rate targets | Must Have | Planned |

**Targets**: ≥90% session completion rate (beta), ≥85% post-launch. ≤3s end-to-end latency.

### EP-9: Privacy & Compliance

| Story ID | Title | Priority | Status |
|----------|-------|----------|--------|
| US-9.1 | Do not persist device GPS location data between sessions | Must Have | Planned |
| US-9.2 | Comply with Alexa Skills Kit developer policies | Must Have | Planned |

### EP-10: Beta Program (Referenced, Not MVP Implementation)

| Story ID | Title | Priority | Status |
|----------|-------|----------|--------|
| US-10.1 | Recruit beta testers from high-traffic WSF routes | Must Have | Planned (Phase 2) |
| US-10.2 | Collect qualitative feedback via post-session survey | Must Have | Planned (Phase 2) |
| US-10.3 | Gate public release on zero incorrect departure reports | Must Have | Planned (Phase 2) |

### EP-11: Extensibility

| Story ID | Title | Priority | Status |
|----------|-------|----------|--------|
| US-11.1 | Implement WSF integration as a reusable operator pattern | Should Have | Planned |

---

## Requirements Traceability

### Functional Requirements

| Requirement ID | Description | Component(s) | Story | Priority |
|----------------|-------------|---------------|-------|----------|
| FR-origin.1 | Infer origin from device GPS; state name aloud | OriginResolver | US-1.1 | Must Have |
| FR-origin.2 | Prompt for origin when device not near terminal | OriginResolver, SessionController | US-1.2 | Must Have |
| FR-origin.3 | Maintain per-terminal proximity radius config | OriginResolver, S3 Config | US-1.3 | Must Have |
| FR-destination.1 | Fuzzy match destination with silent resolution | DestinationResolver | US-2.1 | Must Have |
| FR-destination.2 | Named error on low-confidence destination | DestinationResolver, ErrorHandler | US-2.2 | Must Have |
| FR-destination.3 | Colloquial name mapping dictionary | DestinationResolver, S3 Config | US-2.3 | Must Have |
| FR-wsf_api.1 | Live API fetch every query; no caching | WSFOperator | US-3.1 | Must Have |
| FR-wsf_api.2 | Support all active WSF routes | WSFOperator | US-3.2 | Must Have |
| FR-wsf_api.3 | Fetch service alerts alongside departures | WSFOperator | US-3.3 | Must Have |
| FR-departure_readout.1 | State destination terminal before times | DepartureReadoutBuilder | US-4.1 | Must Have |
| FR-departure_readout.2 | Up to 3 departures with next-day continuation | DepartureReadoutBuilder | US-4.2 | Must Have |
| FR-departure_readout.3 | 12-hour AM/PM natural spoken format | DepartureReadoutBuilder | US-4.3 | Must Have |
| FR-departure_readout.4 | No custom SSML; plain text TTS | DepartureReadoutBuilder | US-4.4 | Must Have |
| FR-alerts.1 | Inline alert on every affected departure | DepartureReadoutBuilder | US-5.1 | Must Have |
| FR-alerts.2 | Cancellations and delays >15min always surfaced | DepartureReadoutBuilder | US-5.2 | Must Have |
| FR-alerts.3 | Unaffected departures read as "on time" | DepartureReadoutBuilder | US-5.3 | Should Have |
| FR-session.1 | End session immediately after readout | SessionController | US-6.1 | Must Have |
| FR-session.2 | Enforce canonical flow order | SessionController | US-6.2 | Must Have |
| FR-session.3 | Re-invocation required for new query | SessionController | US-6.3 | Must Have |
| FR-error_handling.1 | Honest error on API failure; no fabrication | ErrorHandler | US-7.1 | Must Have |
| FR-error_handling.2 | Every error produces spoken response; zero silent | ErrorHandler | US-7.2 | Must Have |
| FR-error_handling.3 | Named error on unresolvable origin | ErrorHandler | US-7.3 | Must Have |

### Non-Functional Requirements

| Requirement ID | Description | Component(s) | Story | Priority |
|----------------|-------------|---------------|-------|----------|
| NFR-performance.1 | ≤3s end-to-end latency | Latency Budget, WSFOperator | US-8.1 | Must Have |
| NFR-performance.2 | Monitor API latency; timeout triggers error | WSFOperator, CloudWatch | US-3.4 | Must Have |
| NFR-reliability.1 | Session completion ≥90% beta, ≥85% post-launch | SessionController, CloudWatch | US-8.2 | Must Have |
| NFR-reliability.2 | 100% of failures produce spoken error; 0% silent | ErrorHandler | US-7.2 | Must Have |
| NFR-accuracy.1 | Departure times match WSF live data | WSFOperator | US-3.1 | Must Have |
| NFR-accuracy.2 | Alert status reflects current WSF data | WSFOperator | US-3.3 | Must Have |
| NFR-extensibility.1 | WSF integration as reusable operator pattern | FerryOperator interface | US-11.1 | Should Have |
| NFR-privacy.1 | GPS transient-only; no PII in logs | OriginResolver | US-9.1 | Must Have |
| NFR-privacy.2 | Comply with ASK developer policies | Deployment, Certification | US-9.2 | Must Have |

---

## Security Considerations

### Applicable MVP Controls

| Control ID | Category | Requirement | Status |
|------------|----------|-------------|--------|
| SEC-INFRA-001 | Infrastructure | IAM least privilege for Lambda (S3 GetObject, CloudWatch write only) | Planned |
| SEC-INFRA-002 | Infrastructure | S3 bucket policy restricts config to Lambda role | Planned |
| SEC-INFRA-003 | Infrastructure | S3 versioning for config rollback and audit | Planned |
| SEC-TRANS-001 | Transport | TLS 1.2+ on all outbound connections | Planned |
| SEC-PRIV-001 | Privacy | GPS transient-only; never persisted, never logged | Planned |
| SEC-PRIV-002 | Privacy | No PII in CloudWatch logs | Planned |
| SEC-INPUT-001 | Input Validation | Alexa SDK validates request signatures | Planned |
| SEC-INPUT-002 | Input Validation | Destination matched against known terminal set | Planned |
| SEC-MON-001 | Monitoring | CloudWatch metrics for latency, error rate, completion | Planned |
| SEC-MON-002 | Monitoring | CloudWatch alarms on error thresholds | Planned |
| SEC-CHANGE-001 | Change Mgmt | All infrastructure as CDK code | Planned |
| SEC-CHANGE-002 | Change Mgmt | CI/CD pipeline with lint/type/test gates | Planned |
| SEC-CHANGE-003 | Change Mgmt | Code review required before merge | Planned |
| SEC-AVAIL-001 | Availability | Graceful degradation on WSF API failure | Planned |
| SEC-AVAIL-002 | Availability | Lambda timeout (8s) and concurrency config | Planned |
| SEC-VENDOR-001 | Vendor | WSF API dependency with ~1500ms timeout and degradation path | Planned |

### Deferred Controls (No User Accounts / No Persistent Data in MVP)

- SEC-AUTH-001 through SEC-AUTH-005 (authentication)
- SEC-AUTHZ-001 through SEC-AUTHZ-005 (authorization)
- SEC-AUDIT-001 through SEC-AUDIT-004 (audit logging)
- SEC-DATA-001 through SEC-DATA-004 (data protection beyond TLS)

These controls apply if future features add user accounts, persistent data, or multi-tenant isolation.

### STRIDE Threat Model Summary

| ID | Category | Threat | Risk | Mitigation |
|----|----------|--------|------|------------|
| T-001 | Spoofing | Fabricated Alexa skill invocation | Medium | Alexa SDK request signature validation (SEC-INPUT-001) |
| T-002 | Tampering | S3 config file modification | Medium | IAM least privilege, S3 versioning, restrictive bucket policy |
| T-003 | Repudiation | Unattributed infrastructure changes | Low | CloudWatch audit logging, CDK IaC, CI/CD pipeline |
| T-004 | Info Disclosure | GPS coordinate leakage via logs | High | Transient-only processing; never persisted, never logged (SEC-PRIV-001) |
| T-005 | Info Disclosure | PII exposure in CloudWatch logs | Medium | No-PII-in-logs policy; structured logging with no user data (SEC-PRIV-002) |
| T-006 | DoS | Lambda throttling or WSF API unavailability | High | Concurrency limits, graceful degradation, honest errors, CloudWatch alarms |
| T-007 | Elevation | Over-permissioned Lambda role | Medium | IAM least privilege (SEC-INFRA-001) |
| T-008 | Tampering | WSF API response MITM | Medium | HTTPS/TLS 1.2+ (SEC-TRANS-001) |
| T-009 | Tampering | Malformed destination input | Low | Fuzzy match against known terminal set; rejects unknowns (SEC-INPUT-002) |

### Privacy Architecture

- GPS coordinates: transient in function-local variables only; discarded after origin resolution
- User voice input: not logged, not stored (Alexa platform handles ASR)
- Session history: none; no user identity maintained
- CloudWatch logs: session_id, timestamp, phase, terminal names (official only), error types, latency -- no PII

---

## API Contract

### Alexa Skill Interface

**Invocation name**: `charon`

**Permissions**: Device Address API (GPS coordinates for origin inference via Geolocation interface)

| Intent | Description | Slots | Response |
|--------|-------------|-------|----------|
| LaunchRequest | Skill opened without destination | None | "Where are you headed?" (`shouldEndSession=false`) |
| GetDeparturesIntent | Primary intent; departure time query | `destination` (`AMAZON.SearchQuery`, required) | Spoken departure readout (`shouldEndSession=true`) |
| AMAZON.FallbackIntent | Unrecognized input | None | Spoken error, session end |
| AMAZON.HelpIntent | User asks for help | None | Usage prompt (`shouldEndSession=false`) |
| AMAZON.CancelIntent | User cancels | None | Session end |
| AMAZON.StopIntent | User requests stop | None | Session end |
| SessionEndedRequest | Platform session end signal | None | Log session outcome; no response possible |

**Response format**: Plain text only. No SSML. `shouldEndSession=true` on all final responses; `false` only when prompting for origin or destination.

### WSF API Dependency

**Base URL**: `https://www.wsdot.wa.gov/ferries/api`  
**Authentication**: API access code via `apiaccesscode` query parameter (public registration)  
**Timeout**: ~1500ms hard cutoff  
**Retry**: None (single attempt; retry blows latency budget)  
**Caching**: None for departure times; terminal/route data cacheable via `/cacheflushdate`

**Endpoints Consumed**:

| Endpoint | Path | Purpose | Error Handling |
|----------|------|---------|----------------|
| Schedule Today | `/Schedule/rest/scheduletoday/{DepartingTerminalID}/{ArrivingTerminalID}/true?apiaccesscode={code}` | Today's remaining departures | Any HTTP error or timeout → ApiUnavailable |
| Schedule (date) | `/Schedule/rest/schedule/{TripDate}/{DepartingTerminalID}/{ArrivingTerminalID}?apiaccesscode={code}` | Next-day departures (when 0 remain today) | Any HTTP error or timeout → ApiUnavailable |
| Alerts | `/Schedule/rest/alerts?apiaccesscode={code}` | Active service alerts | Failure is non-fatal; proceed without alerts |
| Terminals | `/Schedule/rest/terminals/{TripDate}?apiaccesscode={code}` | Terminal IDs and names (for config seeding) | Used at build time, not runtime |

**Partial Success Contract**: If alerts endpoint fails but schedule succeeds, departure readout proceeds without alert status. Session failure occurs only when the schedule endpoint fails.

**HTTP Error Handling by Status**:

| Status | Schedule/Terminals | Alerts |
|--------|-------------------|--------|
| 400 | → ApiUnavailable | → Log warning, proceed without alerts |
| 401 | → ApiUnavailable | → Log warning, proceed without alerts |
| 403 | → ApiUnavailable | → Log warning, proceed without alerts |
| 404 | → NoRouteFound | → Log warning, proceed without alerts |
| 500 | → ApiUnavailable | → Log warning, proceed without alerts |

---

## Storage Model

### S3 Config Bucket

**Bucket name**: `charon-config-{env}` (dev, beta, prod)  
**Versioning**: Enabled (rollback + audit trail)  
**Encryption**: AES-256 (S3-managed)  
**Access**: Lambda IAM role with `s3:GetObject` only

| File | Schema | Purpose | Covenant Refs |
|------|--------|---------|---------------|
| `terminals.json` | Array of `{terminal_id, name, lat, lon, radius_km}` | All 17 active WSF terminals with GPS coordinates and proximity radii | FR-origin.1, FR-origin.3, US-1.1, US-1.3, STR-S3-2 |
| `colloquial-names.json` | Object mapping `{lowercase_input: {terminal_name, confidence}}` | ~25+ colloquial inputs mapped to official terminal names | FR-destination.1, FR-destination.3, US-2.1, US-2.3, STR-S3-3 |

### CloudWatch

**Metrics Namespace**: `Charon`  
**Dimensions**: `Environment`, `ErrorType`

| Metric | Description | Covenant Refs |
|--------|-------------|---------------|
| SessionLatencyMs | End-to-end latency per session | NFR-performance.1, US-8.1 |
| OriginResolutionLatencyMs | Origin resolution phase latency | STR-CW-1 |
| DestinationResolutionLatencyMs | Destination resolution phase latency | STR-CW-1 |
| WSFApiFetchLatencyMs | WSF API fetch latency | NFR-performance.2, US-3.4 |
| SessionCompletionRate | Percentage reaching departure readout | NFR-reliability.1, US-8.2 |
| ErrorRate | Error rate by error type | STR-CW-1 |

**Structured Logs**:
- Format: JSON
- Fields: `session_id`, `timestamp`, `phase`, `origin_terminal`, `destination_terminal`, `error_type`, `latency_ms`, `session_outcome`
- PII policy: No GPS coordinates, no user voice input, no user identity (NFR-privacy.1)

### In-Memory Cache

Module-level variables loaded on Lambda cold start from S3. Reused across warm invocations without additional S3 reads. Refreshed on next cold start (picks up any S3 file changes). No TTL-based invalidation for MVP.

### Transient Data Policy

No user data, no session state, no GPS persistence. All runtime data exists only in Lambda function-local variables and is released on invocation completion.

---

## Component Architecture

### Six Components

| Component | Responsibility | Requirements | Stories |
|-----------|---------------|--------------|---------|
| **OriginResolver** | Read device GPS from Alexa context. Load terminal radii from S3 cache. Resolve nearest terminal within radius, or signal prompt needed. GPS discarded after resolution. | FR-origin.1, FR-origin.2, FR-origin.3 | US-1.1, US-1.2, US-1.3 |
| **DestinationResolver** | Load colloquial name mapping from S3 cache. Exact lookup then fuzzy match with confidence threshold. Silent resolve on high confidence, named error on low. | FR-destination.1, FR-destination.2, FR-destination.3 | US-2.1, US-2.2, US-2.3 |
| **FerryOperatorAdapter (WSFOperator)** | Interface-based abstraction. WSFOperator fetches departures and alerts from WSF REST API. Enforces ~1500ms timeout. Implements `FerryOperator` Protocol. | FR-wsf_api.1-3, NFR-extensibility.1 | US-3.1-3.4, US-11.1 |
| **DepartureReadoutBuilder** | Format up to 3 departures in 12-hour AM/PM natural speech with inline alert status. Handle next-day continuation. Produce plain text (no SSML). | FR-departure_readout.1-4, FR-alerts.1-3 | US-4.1-4.4, US-5.1-5.3 |
| **SessionController** | Enforce canonical flow as state machine: Origin → Destination → Readout → End. Set `shouldEndSession=true` on every final response. | FR-session.1-3 | US-6.1-6.3 |
| **ErrorHandler** | Map all failure types to honest spoken messages naming unresolved inputs. Zero silent failures. Log error type and session outcome. | FR-error_handling.1-3, NFR-reliability.2 | US-7.1-7.3 |

### FerryOperator Protocol Interface

```python
from typing import Protocol

class FerryOperator(Protocol):
    def get_departures(self, origin: str, destination: str) -> DepartureResult: ...
    def get_service_alerts(self, route_id: str) -> list[Alert]: ...
    def get_terminals(self) -> list[Terminal]: ...
    def resolve_terminal_name(self, input: str) -> Terminal: ...
```

WSFOperator is the sole v1 implementation. No runtime operator selection in v1 -- WSFOperator instantiated directly. Python Protocol (structural subtyping) used instead of ABC to avoid import coupling.

### Data Flow (Canonical Session)

```
Alexa → SessionController → OriginResolver → (GPS resolve or prompt)
                          → DestinationResolver → (fuzzy match or error)
                          → WSFOperator → (departures + alerts from WSF API)
                          → DepartureReadoutBuilder → (formatted speech)
       ← SessionController ← Response (speech + shouldEndSession=true)
```

Error at any step → ErrorHandler → spoken error → session end.

### Latency Budget

| Phase | Budget | Notes |
|-------|--------|-------|
| Alexa platform overhead | ~500ms | Not controllable |
| Lambda cold start | ~500ms | 100-300ms typical on ARM64; SnapStart post-beta |
| S3 config load (cold start) | ~100ms | Cached in-memory on warm |
| Origin resolution | ~10ms | In-memory haversine calc |
| Destination resolution | ~10ms | In-memory dict + rapidfuzz |
| **WSF API fetch** | **~1500ms** | **Dominant cost, hard timeout** |
| Readout formatting | ~10ms | String operations |
| Buffer | ~370ms | Variance absorption |
| **Total** | **≤3000ms** | |

Warm invocations gain ~600ms headroom (no cold start, no S3 read).

---

## No UI Changes

Charon is voice-only. The design covenant defines visual components (DepartureCard, AlexaShowCard, StatusBadge, ErrorMessage, etc.) for future Alexa display device support -- these are **not in MVP scope**.

**Exception**: The `SkillStoreListingCard` (comp-007) is needed for Alexa certification submission. This is a static asset (hero image 1024x500px, icon 512x512px) created for the skill store listing, not a runtime component.

---

## Dependencies

### External Dependencies

| Dependency | Version | Purpose |
|------------|---------|---------|
| WSF REST API | N/A (public service) | Live departure times, alerts, terminal data |
| Alexa Skills Kit SDK (`ask-sdk`) | 1.x | Alexa request/response handling |
| AWS Lambda (Python 3.12+) | Runtime | Compute |
| AWS S3 | Service | Terminal config storage |
| AWS CloudWatch | Service | Metrics and structured logs |
| AWS CDK (Python) | 2.x | Infrastructure as code |
| rapidfuzz | 3.x | Fuzzy string matching for destination resolution |
| haversine | 2.9.x | GPS distance calculation for origin resolution |
| boto3 | 1.x | S3 and CloudWatch client |
| pytest | 8.x | Unit and integration tests |
| responses | 0.25.x | WSF API HTTP mocking for integration tests |

### Internal Dependencies

None (greenfield project).

### Blocked By

- WSF API access code registration (action item from research)

---

## Risks

| Risk | Likelihood | Impact | Mitigation |
|------|------------|--------|------------|
| WSF API unavailability or schema changes | Medium | High | Honest error handling on every failure; monitor API health; POC validates actual schema before implementation |
| Origin misresolution (device not near terminal) | Medium | High | Prompt user for origin explicitly when GPS confidence is insufficient; never silent fallback |
| Destination misresolution (colloquial names) | High | Medium | Two-tier matching with configurable confidence threshold; named error on low confidence; tunable via config |
| Fabricated or stale schedule data | Low | Critical | Live API fetch every query; zero caching; session ends on any API failure |
| Scope creep beyond departure times | High | Medium | Strict MVP discipline; non-goals explicitly documented; covenant governance prevents unauthorized expansion |
| Alexa Geolocation only available on mobile/Echo Auto | Confirmed | Medium | Tiered location strategy; explicit prompt for stationary devices; primary commuter value is Echo Auto |
| WSF API response schema differs from covenant models | High | Medium | POC fetch validates actual schema; data model built from real API responses, not assumed schemas |
| rapidfuzz C extension Lambda packaging | Medium | Low | Docker-based packaging for Lambda ARM64 target; validate in CI |
| TTS naturalness issues | Low | Low | Rely on Alexa default TTS; address only if beta surfaces comprehension failures |
| Cold start billing increase (Aug 2025) | Low | Low | Monitor cost; evaluate SnapStart post-beta for optimization |

---

## Open Questions

1. What is the exact WSF API response schema for `/scheduletoday`? (Resolved by POC fetch -- action item from research)
2. What is the Alexa Geolocation interface accuracy on Echo Auto in moving vehicles? (Validated during beta)
3. Should the confidence threshold for silent resolution be 85 or adjusted based on ASR testing? (Tunable via config; validated during beta)
4. Are there WSF terminals that should have asymmetric radii (e.g., Colman Dock in downtown Seattle has urban density that may cause false positives)? (Validated during terminal config seeding)

---

## References

- Research document: [specs/features/001-charon-mvp/research.md](research.md)
- Covenant chain: vision (0), prd (1), stories (2), experience (3), design (4), roadmap (5), arch (6), api (7), storage (8), test (10), security (11), compliance (12)
- Templates: [specs/features/_templates/research.md](../_templates/research.md), [specs/features/_templates/feature-spec.md](../_templates/feature-spec.md)
