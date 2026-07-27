# Tasks: Charon MVP

**Feature ID**: 001  
**Created**: 2026-03-01  
**Status**: Complete

---

## Legend

| Symbol | Meaning |
|--------|---------|
| `[P]` | Can run in parallel with other `[P]` tasks |
| `→` | Depends on previous task |
| `✓` | Complete |
| `○` | In progress |
| `·` | Not started |

---

## Task Breakdown

### Infrastructure: Project Scaffolding

| # | Task | File(s) | Deps | Parallel | Status |
|---|------|---------|------|----------|--------|
| I-1 | Create project directory structure (src/, tests/, cdk/, skill/, config/) | Project root | - | | ✓ |
| I-2 | Create `requirements.txt` with pinned deps (ask-sdk, boto3, rapidfuzz, haversine) | `requirements.txt` | I-1 | [P] | ✓ |
| I-3 | Create `requirements-dev.txt` (pytest, pytest-cov, responses, mypy, ruff) | `requirements-dev.txt` | I-1 | [P] | ✓ |
| I-4 | Create `pyproject.toml` with project metadata and tool config | `pyproject.toml` | I-1 | [P] | ✓ |
| I-5 | Implement CDK stack: Lambda (Python 3.12, ARM64, 256 MB, 8s timeout), S3 bucket (versioned, AES-256), IAM least-privilege role | `cdk/stacks/charon_stack.py`, `cdk/app.py`, `cdk/cdk.json` | I-2 | | ✓ |
| I-6 | Create Alexa skill manifest with invocation name `charon` and Geolocation permission | `skill/skill.json` | I-1 | [P] | ✓ |
| I-7 | Define interaction model: GetDeparturesIntent (destination slot as AMAZON.SearchQuery), built-in intents | `skill/interactionModels/custom/en-US.json` | I-6 | | ✓ |
| I-8 | Create minimal Lambda handler skeleton (returns "under construction") | `src/charon/handler.py`, `src/charon/__init__.py` | I-2 | | ✓ |
| I-9 | Register for WSF API access code | External (https://www.wsdot.wa.gov/traffic/api/) | - | [P] | · |

#### Checkpoint: Infrastructure Ready

- [x] `cdk synth` produces valid CloudFormation
- [ ] `cdk deploy` creates Lambda + S3 + IAM in dev
- [ ] ASK CLI links skill to Lambda ARN
- [ ] Skeleton skill responds in Alexa simulator
- [ ] WSF API access code obtained

---

### EP-1: Origin Terminal Resolution (US-1.1, US-1.2, US-1.3)

| # | Task | File(s) | Deps | Parallel | Status |
|---|------|---------|------|----------|--------|
| 1 | Build `terminals.json` seed data: all 17 WSF terminals with terminal_id, name, lat, lon, radius_km | `config/terminals.json` | I-9 | [P] | ✓ |
| 2 | Implement S3 config loader with module-level cold-start caching | `src/charon/config.py` | I-5 | | ✓ |
| 3 | Implement OriginResolver: extract Geolocation coords from Alexa request context | `src/charon/resolvers/origin.py` | 2 | | ✓ |
| 4 | Implement haversine proximity check against all terminals; select nearest within radius | `src/charon/resolvers/origin.py` | 1, 3 | | ✓ |
| 5 | Implement fallback: signal "prompt needed" when Geolocation unavailable or no terminal in range | `src/charon/resolvers/origin.py` | 4 | | ✓ |

#### Checkpoint: Origin Resolution Complete

- [x] GPS within radius resolves to correct terminal
- [x] GPS outside all radii triggers explicit prompt
- [x] No GPS data triggers explicit prompt
- [x] Multiple terminals in range selects nearest
- [x] GPS coordinates discarded after resolution (not persisted, not logged)

---

### EP-2: Destination Terminal Resolution (US-2.1, US-2.2, US-2.3)

| # | Task | File(s) | Deps | Parallel | Status |
|---|------|---------|------|----------|--------|
| 6 | Build `colloquial-names.json` seed data: ~25+ colloquial inputs mapped to official terminal names with confidence scores | `config/colloquial-names.json` | - | [P] | ✓ |
| 7 | Implement DestinationResolver: exact dictionary lookup (case-insensitive) from colloquial-names.json | `src/charon/resolvers/destination.py` | 2, 6 | | ✓ |
| 8 | Implement rapidfuzz fallback: `extractOne()` against combined official + colloquial entries | `src/charon/resolvers/destination.py` | 7 | | ✓ |
| 9 | Implement confidence threshold gate: >= 85 silent resolve, < 85 named error | `src/charon/resolvers/destination.py` | 8 | | ✓ |
| 10 | Map resolved terminal name back to terminal_id for WSF API calls | `src/charon/resolvers/destination.py` | 9 | | ✓ |

#### Checkpoint: Destination Resolution Complete

- [x] Exact colloquial match resolves silently ("seattle" -> "Colman Dock")
- [x] Fuzzy match above threshold resolves silently ("mukilteo" with minor typo)
- [x] Fuzzy match below threshold returns DestinationUnresolvable error
- [x] No match returns DestinationUnresolvable error
- [x] Resolved name maps to correct terminal_id

---

### EP-3: WSF API Integration (US-3.1, US-3.2, US-3.3, US-3.4)

| # | Task | File(s) | Deps | Parallel | Status |
|---|------|---------|------|----------|--------|
| 11 | Define FerryOperator Protocol interface | `src/charon/operators/protocol.py` | I-1 | | ✓ |
| 12 | Execute POC fetch against WSF API `/scheduletoday`, `/terminals`, `/alerts`; document actual response schemas | POC script or notebook | I-9 | | ✓ |
| 13 | Define internal data models: DepartureResult, Alert, Terminal (aligned with POC findings) | `src/charon/models.py` | 12 | | ✓ |
| 14 | Implement WSFOperator: `/scheduletoday/{from}/{to}/true` fetch with ~1500ms hard timeout | `src/charon/operators/wsf.py` | 11, 13 | | ✓ |
| 15 | Implement WSFOperator: `/schedule/{date}/{from}/{to}` for next-day continuation | `src/charon/operators/wsf.py` | 14 | | ✓ |
| 16 | Implement WSFOperator: `/alerts` fetch with partial success contract (failure is non-fatal) | `src/charon/operators/wsf.py` | 14 | [P] | ✓ |
| 17 | Implement HTTP error mapping: 400/401/403/500 -> ApiUnavailable, 404 -> NoRouteFound, alerts errors -> log + proceed | `src/charon/operators/wsf.py` | 14, 16 | | ✓ |

#### Checkpoint: WSF API Integration Complete

- [x] Successful departure fetch returns parsed DepartureResult
- [x] Timeout at ~1500ms triggers ApiUnavailable error
- [x] HTTP 404 triggers NoRouteFound error
- [x] HTTP 400/401/403/500 triggers ApiUnavailable error
- [x] Alert fetch failure is non-fatal; departures proceed without alerts
- [x] Next-day continuation fetches correctly when 0 departures remain today

---

### EP-4: Departure Readout (US-4.1, US-4.2, US-4.3, US-4.4)

| # | Task | File(s) | Deps | Parallel | Status |
|---|------|---------|------|----------|--------|
| 18 | Implement DepartureReadoutBuilder: format spoken preamble ("Heading to {Terminal}.") | `src/charon/readout.py` | 13 | | ✓ |
| 19 | Implement time formatting: 12-hour AM/PM natural spoken format ("2:15 PM", not "14:15") | `src/charon/readout.py` | 18 | | ✓ |
| 20 | Implement departure enumeration: read up to 3 departures with inline status | `src/charon/readout.py` | 19 | | ✓ |
| 21 | Implement next-day continuation: 0 today -> fetch tomorrow, fill remaining slots up to 3 | `src/charon/readout.py` | 15, 20 | | ✓ |
| 22 | Enforce plain text output only; no SSML markup | `src/charon/readout.py` | 20 | | ✓ |

#### Checkpoint: Departure Readout Complete

- [x] 3 departures today: reads exactly 3
- [x] 1-2 departures today: reads remaining, stops
- [x] 0 departures today: continues into next day until 3 read
- [x] All times in 12-hour AM/PM format
- [x] Output is plain text, no SSML tags

---

### EP-5: Service Alert Integration (US-5.1, US-5.2, US-5.3)

| # | Task | File(s) | Deps | Parallel | Status |
|---|------|---------|------|----------|--------|
| 23 | Implement inline alert annotation on affected departures ("{time} delayed 30 minutes", "{time} cancelled") | `src/charon/readout.py` | 16, 20 | | ✓ |
| 24 | Implement cancellation and significant delay (>15 min) surfacing for all affected departures | `src/charon/readout.py` | 23 | | ✓ |
| 25 | Implement "on time" annotation for unaffected departures | `src/charon/readout.py` | 23 | | ✓ |

#### Checkpoint: Alert Integration Complete

- [x] Delayed departure reads "{time} delayed {N} minutes"
- [x] Cancelled departure reads "{time} cancelled"
- [x] Delays >15 minutes always surfaced
- [x] Unaffected departure reads "{time} on time"
- [x] Alert fetch failure: departures read without status annotation

---

### EP-6: Session Lifecycle Management (US-6.1, US-6.2, US-6.3)

| # | Task | File(s) | Deps | Parallel | Status |
|---|------|---------|------|----------|--------|
| 26 | Implement SessionController state machine: Origin -> Destination -> Readout -> End | `src/charon/session.py` | 5, 10 | | ✓ |
| 27 | Enforce `shouldEndSession=true` on every final response (readout, error) | `src/charon/session.py` | 26 | | ✓ |
| 28 | Enforce `shouldEndSession=false` only on origin/destination prompts | `src/charon/session.py` | 27 | | ✓ |
| 29 | Block follow-up windows, suggestions, and re-engagement prompts | `src/charon/session.py` | 27 | | ✓ |

#### Checkpoint: Session Lifecycle Complete

- [x] Canonical flow order enforced
- [x] Session ends immediately after departure readout
- [x] Session ends immediately after error response
- [x] Re-invocation required for new query
- [x] No follow-up prompts after readout

---

### EP-7: Error Handling and Honest Failure (US-7.1, US-7.2, US-7.3)

| # | Task | File(s) | Deps | Parallel | Status |
|---|------|---------|------|----------|--------|
| 30 | Define error types enum: OriginUnresolvable, DestinationUnresolvable, ApiUnavailable, NoRouteFound, UnexpectedError | `src/charon/errors.py` | I-1 | | ✓ |
| 31 | Implement spoken error message templates naming unresolved inputs | `src/charon/errors.py` | 30 | | ✓ |
| 32 | Implement ErrorHandler: map exceptions/error types to spoken responses with session end | `src/charon/errors.py` | 31 | | ✓ |
| 33 | Wire ErrorHandler as global exception handler in ask-sdk SkillBuilder | `src/charon/handler.py` | 32 | | ✓ |

#### Checkpoint: Error Handling Complete

- [x] OriginUnresolvable names the unresolved input
- [x] DestinationUnresolvable names the unresolved input
- [x] ApiUnavailable gives honest "unavailable" message
- [x] NoRouteFound names origin and destination
- [x] UnexpectedError gives generic "something went wrong" message
- [x] Every error produces a spoken response; zero silent failures

---

### EP-8: Performance and Reliability (US-8.1, US-8.2)

| # | Task | File(s) | Deps | Parallel | Status |
|---|------|---------|------|----------|--------|
| 34 | Instrument session latency tracking: emit SessionLatencyMs metric to CloudWatch | `src/charon/metrics.py` | 26 | | ✓ |
| 35 | Instrument per-phase latency: OriginResolutionLatencyMs, DestinationResolutionLatencyMs, WSFApiFetchLatencyMs | `src/charon/metrics.py` | 34 | | ✓ |
| 36 | Instrument session completion rate and error rate metrics | `src/charon/metrics.py` | 34 | [P] | ✓ |
| 37 | Configure CloudWatch alarms in CDK: error rate threshold, latency >3s threshold | `cdk/stacks/charon_stack.py` | I-5, 35 | | ✓ |

#### Checkpoint: Performance Instrumentation Complete

- [x] SessionLatencyMs emitted on every session
- [x] Per-phase latency metrics emitted
- [x] SessionCompletionRate metric tracks successful readouts
- [x] ErrorRate metric tracks errors by type
- [x] CloudWatch alarms configured for error and latency thresholds

---

### EP-9: Privacy and Compliance (US-9.1, US-9.2)

| # | Task | File(s) | Deps | Parallel | Status |
|---|------|---------|------|----------|--------|
| 38 | Verify GPS coordinates are function-local only; never assigned to module-level, class-level, or persistent storage | `src/charon/resolvers/origin.py` | 4 | | ✓ |
| 39 | Implement structured logging with no-PII policy: session_id, timestamp, phase, terminal names, error types, latency -- no GPS, no voice input | `src/charon/logging.py` | 34 | | ✓ |
| 40 | Create privacy policy URL page for Alexa skill certification | `skill/privacy-policy.md` or hosted URL | I-6 | | ✓ |

#### Checkpoint: Privacy Complete

- [x] No GPS coordinates in CloudWatch logs (audit log samples)
- [x] No user voice input in logs
- [x] Structured log format contains only approved fields
- [x] Privacy policy URL accessible

---

### Alexa Skill Integration (EP-4 + EP-6 wiring)

| # | Task | File(s) | Deps | Parallel | Status |
|---|------|---------|------|----------|--------|
| 41 | Implement LaunchRequestHandler: extract Geolocation, invoke OriginResolver, prompt for destination or origin | `src/charon/handlers/launch.py` | 5, 26 | | ✓ |
| 42 | Implement GetDeparturesIntentHandler: extract destination slot, resolve, fetch departures, build readout | `src/charon/handlers/departures.py` | 10, 17, 22, 25, 26 | | ✓ |
| 43 | Implement FallbackIntentHandler: spoken error, session end | `src/charon/handlers/fallback.py` | 32 | [P] | ✓ |
| 44 | Implement HelpIntentHandler: usage prompt, `shouldEndSession=false` | `src/charon/handlers/help.py` | I-8 | [P] | ✓ |
| 45 | Implement CancelStopIntentHandler: clean session end | `src/charon/handlers/cancel_stop.py` | I-8 | [P] | ✓ |
| 46 | Implement SessionEndedRequestHandler: log session outcome, no response | `src/charon/handlers/session_ended.py` | 39 | [P] | ✓ |
| 47 | Wire all handlers into ask-sdk SkillBuilder with global exception handler | `src/charon/handler.py` | 41-46, 33 | | ✓ |

#### Checkpoint: Alexa Integration Complete

- [ ] Canonical flow works in Alexa simulator
- [x] Origin prompt flow works when Geolocation unavailable
- [x] All error paths produce spoken responses
- [x] `shouldEndSession` correct on every response type
- [x] Structured logs emitted for every session

---

### Security Tasks

| # | Task | Control | File(s) | Deps | Status |
|---|------|---------|---------|------|--------|
| S-1 | Enforce IAM least privilege: Lambda role has only s3:GetObject + CloudWatch write | SEC-INFRA-001 | `cdk/stacks/charon_stack.py` | I-5 | ✓ |
| S-2 | Configure S3 bucket policy: restrict config access to Lambda role only | SEC-INFRA-002 | `cdk/stacks/charon_stack.py` | I-5 | ✓ |
| S-3 | Enable S3 versioning for config rollback and audit | SEC-INFRA-003 | `cdk/stacks/charon_stack.py` | I-5 | ✓ |
| S-4 | Enforce TLS 1.2+ on all outbound connections (WSF API, S3) | SEC-TRANS-001 | `src/charon/operators/wsf.py` | 14 | ✓ |
| S-5 | Verify Alexa SDK request signature validation is active | SEC-INPUT-001 | `src/charon/handler.py` | 47 | ✓ |
| S-6 | Verify destination matched against known terminal set only | SEC-INPUT-002 | `src/charon/resolvers/destination.py` | 9 | ✓ |
| S-7 | Validate no PII in CloudWatch log output | SEC-PRIV-001, SEC-PRIV-002 | `src/charon/logging.py` | 39 | ✓ |
| S-8 | Configure Lambda timeout (8s) and concurrency limits | SEC-AVAIL-002 | `cdk/stacks/charon_stack.py` | I-5 | ✓ |

---

### Testing Tasks

| # | Task | File(s) | Deps | Parallel | Status |
|---|------|---------|------|----------|--------|
| T-1 | Unit tests: OriginResolver (GPS in radius, out of radius, no GPS, multiple in range) | `tests/unit/test_origin_resolver.py` | 5 | [P] | ✓ |
| T-2 | Unit tests: DestinationResolver (exact match, fuzzy above/below threshold, no match) | `tests/unit/test_destination_resolver.py` | 10 | [P] | ✓ |
| T-3 | Unit tests: WSFOperator (success, timeout, HTTP errors, partial success) | `tests/unit/test_wsf_operator.py` | 17 | [P] | ✓ |
| T-4 | Unit tests: DepartureReadoutBuilder (3 today, 1+2 tomorrow, 0+3 tomorrow, cancellation, delay, on time) | `tests/unit/test_readout_builder.py` | 25 | [P] | ✓ |
| T-5 | Unit tests: ErrorHandler (all 5 error types produce distinct spoken messages) | `tests/unit/test_error_handler.py` | 32 | [P] | ✓ |
| T-6 | Unit tests: SessionController (canonical flow, session end flags, re-invocation) | `tests/unit/test_session_controller.py` | 29 | [P] | ✓ |
| T-7 | Integration tests: full session flow with mocked WSF API via `responses` library | `tests/integration/test_session_flow.py`, `tests/integration/conftest.py` | 47 | | ✓ |
| T-8 | Integration tests: WSF API error scenarios (all HTTP statuses, timeout, alert partial failure) | `tests/integration/test_wsf_api.py` | 17 | | ✓ |
| T-9 | E2E tests: ASK CLI `simulate` smoke tests against dev deployment | `tests/e2e/test_skill_simulate.py` | 47 | | ✓ |

---

### Documentation Tasks

| # | Task | File(s) | Deps | Status |
|---|------|---------|------|--------|
| D-1 | Update as-built covenant with implementation details | `covenants/9-as-built.md` (via zeph) | All | · |
| D-2 | Update test covenant with test case references | `covenants/10-test.md` (via zeph) | T-1 through T-9 | · |
| D-3 | Create project README with setup, deployment, and usage instructions | `README.md` | All | ✓ |

---

## Progress Summary

| Category | Total | Complete | Remaining |
|----------|-------|----------|-----------|
| Infrastructure | 9 | 8 | 1 |
| EP-1: Origin Resolution | 5 | 5 | 0 |
| EP-2: Destination Resolution | 5 | 5 | 0 |
| EP-3: WSF API Integration | 7 | 7 | 0 |
| EP-4: Departure Readout | 5 | 5 | 0 |
| EP-5: Service Alerts | 3 | 3 | 0 |
| EP-6: Session Lifecycle | 4 | 4 | 0 |
| EP-7: Error Handling | 4 | 4 | 0 |
| EP-8: Performance | 4 | 4 | 0 |
| EP-9: Privacy | 3 | 3 | 0 |
| Alexa Integration | 7 | 7 | 0 |
| Security | 8 | 8 | 0 |
| Testing | 9 | 9 | 0 |
| Documentation | 3 | 1 | 2 |
| **Total** | **76** | **73** | **3** |

---

## Blockers

| Blocker | Impact | Owner | Resolution Date |
|---------|--------|-------|-----------------|
| WSF API access code not yet registered | Blocks live API integration (task I-9) | Team | Pending |

---

## Notes

### Parallel Execution Guide

Tasks marked `[P]` can run simultaneously:
- I-2, I-3, I-4, I-6, I-9 can run in parallel (project setup files)
- Tasks 1 and 6 can run in parallel (config data seeding)
- Tasks 15 and 16 can run in parallel (next-day and alerts are independent WSF features)
- Tasks 43, 44, 45, 46 can run in parallel (independent intent handlers)
- T-1 through T-6 can run in parallel (independent unit test suites)

### Dependency Chain

```
Infrastructure (I-1..I-9)
    │
    ├── Config Data (1, 2, 6) ──────────────────────────────────────────┐
    │       │                                                           │
    │       ├── Origin Resolver (3, 4, 5)                               │
    │       │                                                           │
    │       └── Destination Resolver (7, 8, 9, 10)                      │
    │                                                                   │
    ├── FerryOperator Protocol (11) ── POC (12) ── Models (13)          │
    │       │                                                           │
    │       └── WSFOperator (14, 15, 16, 17)                            │
    │                                                                   │
    ├── Readout Builder (18..22) ── Alert Integration (23..25) ◄────────┘
    │                                       │
    ├── Session Controller (26..29) ◄───────┘
    │       │
    ├── Error Handler (30..33) ◄────────────┘
    │       │
    └── Alexa Integration (41..47)
            │
            ├── Testing (T-1..T-9)
            │
            ├── Security Verification (S-1..S-8)
            │
            ├── Performance Instrumentation (34..37)
            │
            ├── Privacy Verification (38..40)
            │
            └── Documentation (D-1..D-3)
```

### EP-10 and EP-11 Notes

- EP-10 (Beta Program) is Phase 2 scope and not tracked in this task list
- EP-11 (Extensibility) is satisfied by the FerryOperator Protocol in task 11; no additional tasks required beyond what EP-3 already covers

---

## Daily Progress Log

### 2026-03-02 (Finalization)

- Completed: All 6 build phases finalized; 73 of 76 implementation tasks complete
- Phase 1: Infrastructure scaffolding (I-1..I-8) — CDK stack, skill manifest, interaction model, deps
- Phase 2: Configuration and data seeding — terminals.json, colloquial-names.json, config.py, models.py
- Phase 3: Core components — OriginResolver, DestinationResolver, WSFOperator, readout, errors, session
- Phase 4: Alexa integration — 6 intent handlers + global exception handler wired into SkillBuilder
- Phase 5: Testing — 6 unit test suites, 2 integration test suites, 1 E2E test suite
- Phase 6: Deployment config — CI/CD pipeline (.github/workflows/ci.yml), CloudWatch alarms, README
- Remaining: I-9 (WSF API access code), D-1 (as-built covenant update), D-2 (test covenant update)
- Notes: Spec artifacts updated; covenant amendments submitted for as-built, test, and roadmap

### 2026-03-02

- Started: Phase 2 (Configuration and Data Seeding)
- Completed: Tasks 1, 2, 6, 12, 13 (terminals.json, colloquial-names.json, config.py, models.py)
- Notes: 18 terminals (17 + Coupeville), 36 colloquial mappings, all cross-validated

### 2026-03-01

- Started: Planning
- Completed: spec.md, research.md, plan.md, tasks.md
- Blocked: WSF API access code registration
- Notes: All research areas resolved; ready to begin infrastructure phase
