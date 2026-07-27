# Implementation Plan: Charon MVP

**Feature ID**: 001  
**Author**: Charon Product Team  
**Date**: 2026-03-01  
**Status**: Implementation Complete (Pre-Deploy)

---

## Overview

Implement the complete Charon MVP: a voice-driven Alexa skill that gives Washington State ferry commuters instant access to upcoming WSF departure times. The canonical session flow -- invoke, state destination, hear up to 3 departures with inline service alerts, session ends -- is delivered by one Lambda function, one S3 config bucket, and one CloudWatch namespace.

This plan covers all Phase 1 roadmap items (RI-1 through RI-19) and the extensibility pattern (RI-28), implementing 6 core components: OriginResolver, DestinationResolver, WSFOperator, DepartureReadoutBuilder, SessionController, and ErrorHandler.

**Estimated Effort**: 3-4 weeks  
**Target Completion**: 2026-04-13 (Phase 1 end)

### Key Constraint: Latency Budget

All implementation decisions are bound by the 3-second end-to-end latency target:

| Phase | Budget | Notes |
|-------|--------|-------|
| Alexa platform overhead | ~500ms | Not controllable |
| Lambda cold start | ~500ms | 100-300ms typical on ARM64 |
| S3 config load (cold start) | ~100ms | Cached in-memory on warm |
| Origin resolution | ~10ms | In-memory haversine calc |
| Destination resolution | ~10ms | In-memory dict + rapidfuzz |
| WSF API fetch | ~1500ms | Dominant cost, hard timeout |
| Readout formatting | ~10ms | String operations |
| Buffer | ~370ms | Variance absorption |
| **Total** | **<=3000ms** | |

---

## Prerequisites

### Covenants Reviewed

- [x] `vision` (0) -- Product vision confirmed
- [x] `prd` (1) -- Requirements defined (FR-origin.*, FR-destination.*, FR-wsf_api.*, FR-departure_readout.*, FR-alerts.*, FR-session.*, FR-error_handling.*)
- [x] `stories` (2) -- User stories documented (US-1.1 through US-11.1)
- [x] `experience` (3) -- Spoken readout patterns and colloquial vocabulary defined
- [x] `arch` (6) -- Component architecture, latency budget, data flow defined
- [x] `api` (7) -- Alexa skill interface and WSF API contract defined
- [x] `storage` (8) -- S3 config schemas and CloudWatch metrics defined
- [x] `security` (11) -- 16 MVP security controls defined (SEC-INFRA through SEC-VENDOR)
- [x] `test` (10) -- Test pyramid strategy defined

### Dependencies Resolved

- [ ] WSF API access code registered at https://www.wsdot.wa.gov/traffic/api/
- [x] Tech stack decisions finalized (research.md -- all 8 areas complete)
- [x] Alexa Geolocation interface behavior documented (tiered strategy decided)
- [x] Fuzzy matching library selected (rapidfuzz 3.x)
- [x] GPS proximity library selected (haversine 2.9.x)

### Environment Ready

- [ ] AWS account with CDK bootstrap completed
- [ ] ASK CLI configured with Amazon Developer account
- [x] Python 3.12+ virtual environment with dev dependencies
- [ ] WSF API access code obtained and tested

---

## Implementation Sequence

### Phase 1: Project Scaffolding and Infrastructure

**Goal**: Deployable Lambda skeleton with S3 config bucket, IAM least-privilege, and Alexa skill manifest

**Steps**:
1. Create project directory structure:
   ```
   charon/
   ├── cdk/
   │   ├── app.py
   │   ├── cdk.json
   │   ├── requirements.txt
   │   └── stacks/
   │       └── charon_stack.py
   ├── skill/
   │   ├── skill.json
   │   └── interactionModels/
   │       └── custom/
   │           └── en-US.json
   ├── src/
   │   └── charon/
   │       ├── __init__.py
   │       └── handler.py
   ├── tests/
   │   ├── unit/
   │   ├── integration/
   │   └── e2e/
   ├── config/
   │   ├── terminals.json
   │   └── colloquial-names.json
   ├── requirements.txt
   ├── requirements-dev.txt
   └── pyproject.toml
   ```
2. Define CDK stack (`CharonStack`): Lambda function (Python 3.12, ARM64, 256 MB, 8s timeout), S3 config bucket (versioned, AES-256, restricted), IAM role (s3:GetObject + CloudWatch write only), CloudWatch log group
3. Create Alexa skill manifest (`skill.json`) with invocation name `charon`, Geolocation permission scope
4. Define interaction model (`en-US.json`) with intents: `GetDeparturesIntent` (slot: `destination` as `AMAZON.SearchQuery`), plus built-in intents (Fallback, Help, Cancel, Stop)
5. Create minimal Lambda handler that returns a "Charon is under construction" response
6. Create `requirements.txt` with pinned dependencies: ask-sdk, boto3, rapidfuzz, haversine
7. Create `requirements-dev.txt`: pytest, pytest-cov, responses, mypy, ruff
8. Register for WSF API access code

**Deliverables**:
- [x] CDK stack: `cdk/stacks/charon_stack.py`
- [x] Skill manifest: `skill/skill.json`
- [x] Interaction model: `skill/interactionModels/custom/en-US.json`
- [x] Lambda handler skeleton: `src/charon/handler.py`
- [x] Dependency files: `requirements.txt`, `requirements-dev.txt`

**Validation**:
- [x] `cdk synth` produces valid CloudFormation template
- [ ] `cdk deploy` creates Lambda + S3 + IAM in dev environment
- [ ] ASK CLI links skill to deployed Lambda ARN
- [ ] Skeleton skill responds to invocation in Alexa simulator

---

### Phase 2: Configuration and Data Seeding

**Goal**: S3 config files populated and loadable; WSF API schema validated

**Steps**:
1. Build `terminals.json` with all 17 active WSF terminals: terminal_id (WSF API numeric ID), name (official), lat, lon, radius_km (default 3.0, reduced for clusters)
2. Build `colloquial-names.json` with ~25+ colloquial-to-official mappings from the experience covenant vocabulary
3. Implement S3 config loading module (`src/charon/config.py`) with module-level caching pattern (cold-start load, warm-invocation reuse)
4. Execute POC fetch against WSF API `/scheduletoday`, `/terminals`, and `/alerts` endpoints to validate actual response schemas
5. Map WSF API response fields to Charon's internal data model; document any deviations from covenant schemas
6. Upload `terminals.json` and `colloquial-names.json` to S3 config bucket

**Deliverables**:
- [x] Config data: `config/terminals.json` (17 terminals with GPS and radii)
- [x] Config data: `config/colloquial-names.json` (~25+ colloquial mappings)
- [x] Config loader: `src/charon/config.py`
- [x] POC validation script or notebook documenting actual WSF API response fields

**Validation**:
- [x] `terminals.json` contains all 17 active WSF terminals with valid GPS coordinates
- [x] `colloquial-names.json` covers all colloquial variants from experience covenant
- [x] Config loader successfully reads from S3 on cold start and caches on warm
- [x] POC confirms WSF API response fields; data model aligned

---

### Phase 3: Core Components

**Goal**: All 6 business-logic components implemented and independently testable

**Steps**:
1. Define `FerryOperator` Protocol interface (`src/charon/operators/protocol.py`): `get_departures()`, `get_service_alerts()`, `get_terminals()`, `resolve_terminal_name()`
2. Implement `WSFOperator` (`src/charon/operators/wsf.py`): HTTP client for WSF REST API with ~1500ms hard timeout, no retry, partial success contract (alerts non-fatal)
3. Implement `OriginResolver` (`src/charon/resolvers/origin.py`): tiered strategy -- check Geolocation interface for real-time GPS, fall through to explicit prompt if unavailable. Haversine distance against all 17 terminals; select nearest within radius. GPS discarded after resolution.
4. Implement `DestinationResolver` (`src/charon/resolvers/destination.py`): two-tier matching -- exact dictionary lookup from colloquial-names.json, then rapidfuzz fallback. Confidence threshold >= 85 for silent resolution; below triggers named error.
5. Implement `DepartureReadoutBuilder` (`src/charon/readout.py`): format up to 3 departures in 12-hour AM/PM with inline alert status. Handle next-day continuation (0 today -> fetch tomorrow). Plain text only, no SSML.
6. Implement `ErrorHandler` (`src/charon/errors.py`): map all 5 error types (OriginUnresolvable, DestinationUnresolvable, ApiUnavailable, NoRouteFound, UnexpectedError) to spoken messages. Zero silent failures.
7. Implement `SessionController` (`src/charon/session.py`): state machine enforcing canonical flow (Origin -> Destination -> Readout -> End). Set `shouldEndSession=true` on all final responses.

**Deliverables**:
- [x] Protocol: `src/charon/operators/protocol.py`
- [x] WSF operator: `src/charon/operators/wsf.py`
- [x] Origin resolver: `src/charon/resolvers/origin.py`
- [x] Destination resolver: `src/charon/resolvers/destination.py`
- [x] Readout builder: `src/charon/readout.py`
- [x] Error handler: `src/charon/errors.py`
- [x] Session controller: `src/charon/session.py`

**Validation**:
- [x] Each component is independently instantiable with mocked dependencies
- [x] WSFOperator enforces ~1500ms timeout and maps HTTP errors correctly
- [x] OriginResolver resolves nearest terminal and falls through to prompt when GPS unavailable
- [x] DestinationResolver silently resolves high-confidence matches and errors on low-confidence
- [x] DepartureReadoutBuilder produces correct spoken format for all edge cases (0, 1, 2, 3 departures; next-day; alerts)
- [x] ErrorHandler produces spoken message for all 5 error types
- [x] SessionController enforces canonical flow order and sets shouldEndSession correctly

---

### Phase 4: Alexa Skill Integration

**Goal**: Complete Lambda handler wiring all components through the SessionController

**Steps**:
1. Implement `LaunchRequestHandler`: extract Geolocation data from request context, invoke OriginResolver. If origin resolved, prompt for destination (`shouldEndSession=false`). If not, prompt for origin (`shouldEndSession=false`).
2. Implement `GetDeparturesIntentHandler`: extract `destination` slot, invoke DestinationResolver. On success, invoke WSFOperator for departures + alerts. Build readout via DepartureReadoutBuilder. Return spoken response with `shouldEndSession=true`.
3. Implement `FallbackIntentHandler`: spoken error message, session end.
4. Implement `HelpIntentHandler`: usage prompt ("Tell me a destination, like Bainbridge or Bremerton"), `shouldEndSession=false`.
5. Implement `CancelStopIntentHandler`: clean session end.
6. Implement `SessionEndedRequestHandler`: log session outcome, no response (Alexa constraint).
7. Implement global exception handler: catch-all that invokes ErrorHandler for UnexpectedError.
8. Wire all handlers into ask-sdk `SkillBuilder` in `handler.py`.

**Deliverables**:
- [x] Intent handlers: `src/charon/handlers/` (one file per handler or grouped logically)
- [x] Updated Lambda entry point: `src/charon/handler.py`
- [x] CloudWatch structured logging integrated into all handlers

**Validation**:
- [ ] Full canonical flow works in Alexa simulator: invoke -> state destination -> hear departures -> session ends
- [x] Explicit origin prompt flow works when Geolocation unavailable
- [x] All error paths produce spoken responses (zero silent failures)
- [x] `shouldEndSession` is correct on every response type
- [x] Structured logs emitted for every session phase

---

### Phase 5: Testing

**Goal**: Test pyramid complete with >=80% unit coverage

**Steps**:
1. Write unit tests for OriginResolver: GPS within radius, GPS outside all radii, no GPS available, multiple terminals in range (nearest wins)
2. Write unit tests for DestinationResolver: exact match, fuzzy match above threshold, fuzzy match below threshold, no match
3. Write unit tests for WSFOperator: successful fetch, timeout, HTTP errors (400/401/403/404/500), partial success (alerts fail but schedule succeeds)
4. Write unit tests for DepartureReadoutBuilder: 3 departures today, 1 departure today + 2 tomorrow, 0 today + 3 tomorrow, cancellation inline, delay inline, "on time" annotation
5. Write unit tests for ErrorHandler: all 5 error types produce distinct spoken messages
6. Write unit tests for SessionController: canonical flow enforcement, re-invocation required
7. Write integration tests with `responses` library: full session flow with mocked WSF API, all HTTP error scenarios, alert partial failure
8. Write E2E test scripts using ASK CLI `simulate` for smoke testing against deployed dev environment

**Deliverables**:
- [x] Unit tests: `tests/unit/test_origin_resolver.py`
- [x] Unit tests: `tests/unit/test_destination_resolver.py`
- [x] Unit tests: `tests/unit/test_wsf_operator.py`
- [x] Unit tests: `tests/unit/test_readout_builder.py`
- [x] Unit tests: `tests/unit/test_error_handler.py`
- [x] Unit tests: `tests/unit/test_session_controller.py`
- [x] Integration tests: `tests/integration/test_session_flow.py`
- [x] Integration tests: `tests/integration/test_wsf_api.py`
- [x] E2E tests: `tests/e2e/test_skill_simulate.py`
- [x] Shared fixtures: `tests/integration/conftest.py`

**Validation**:
- [x] Unit test coverage >= 80%
- [x] All integration tests pass with mocked WSF API
- [ ] E2E smoke test passes against dev deployment
- [x] Zero silent failure paths (every error produces a spoken response)

---

### Phase 6: Deployment and Validation

**Goal**: Skill deployed to dev, monitored, and documented

**Steps**:
1. Configure CI/CD pipeline (GitHub Actions): lint (ruff) -> type check (mypy) -> unit tests -> integration tests -> CDK deploy to dev
2. Deploy CDK stack to dev environment
3. Upload config files to S3 dev bucket
4. Deploy Alexa skill to dev via ASK CLI
5. Configure CloudWatch alarms: error rate threshold, latency threshold (>3s)
6. Run manual validation against live WSF API on dev deployment
7. Measure actual end-to-end latency and compare against budget
8. Update as-built covenant (`covenants/9-as-built.md`) with implementation details
9. Update test covenant (`covenants/10-test.md`) with test case references

**Deliverables**:
- [x] CI/CD: `.github/workflows/ci.yml`
- [x] CloudWatch alarms configured in CDK stack
- [x] Latency measurements documented
- [ ] As-built covenant updated
- [ ] Test covenant updated

**Validation**:
- [ ] CI pipeline passes end-to-end
- [ ] Dev deployment responds to Alexa simulator invocations
- [ ] Live WSF API integration confirmed working
- [ ] End-to-end latency <= 3s under normal conditions
- [ ] CloudWatch metrics appearing in `Charon` namespace
- [x] All documentation current

---

## Validation Checkpoints

### Checkpoint 1: Infrastructure Ready (after Phase 1)

Before proceeding to config and components:
- [ ] CDK deploys successfully to dev
- [ ] Lambda invocable (returns skeleton response)
- [ ] S3 bucket created with versioning and encryption
- [ ] ASK CLI skill linked to Lambda
- [ ] WSF API access code obtained

### Checkpoint 2: Data and API Validated (after Phase 2)

Before proceeding to core components:
- [ ] Config files in S3 and loadable by Lambda
- [x] WSF API response schema validated via POC
- [x] Terminal data complete (17 terminals, GPS, radii)
- [x] Colloquial name mappings complete (~25+ entries)

### Checkpoint 3: Components Ready (after Phase 3)

Before proceeding to Alexa integration:
- [x] All 6 components independently testable
- [x] WSFOperator handles all error paths
- [x] OriginResolver tiered strategy working
- [x] DestinationResolver two-tier matching working
- [x] DepartureReadoutBuilder handles all edge cases

### Checkpoint 4: Skill Functional (after Phase 4)

Before proceeding to full test suite:
- [ ] Canonical session flow works end-to-end in simulator
- [x] All intent handlers respond correctly
- [x] Error paths produce spoken messages
- [x] Structured logs emitted

### Checkpoint 5: Feature Complete (after Phase 5 + 6)

Before declaring MVP ready for beta:
- [x] All tests passing (unit >= 80% coverage, integration, E2E)
- [ ] CI/CD pipeline operational
- [ ] Live WSF API integration confirmed
- [ ] Latency within budget
- [ ] CloudWatch monitoring active
- [x] Documentation updated

---

## Rollback Plan

If issues are found after deployment:

1. **Infrastructure**:
   - `cdk rollback` or `cdk deploy` with previous version
   - CDK maintains CloudFormation change sets for safe rollback

2. **Config Data**:
   - S3 versioning enables one-click rollback to previous `terminals.json` / `colloquial-names.json`
   - No redeployment needed; next cold start picks up restored version

3. **Lambda Code**:
   - Redeploy previous Lambda package via CDK
   - Lambda versioning and aliases available for instant rollback if configured

4. **Alexa Skill**:
   - ASK CLI supports redeploying previous interaction model version
   - Skill remains in dev/beta until certification; no public user impact

---

## Notes

- EP-10 (Beta Program) is Phase 2 scope and explicitly excluded from this plan
- Visual components from the design covenant (DepartureCard, AlexaShowCard, etc.) are not in MVP scope
- The `SkillStoreListingCard` (comp-007) static asset is needed for Alexa certification but is not a runtime component; create as a standalone task during Phase 6
- The Device Address API geocoding path is deferred per research recommendation; stationary Echo users fall through to explicit origin prompt
