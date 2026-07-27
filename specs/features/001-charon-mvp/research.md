# Research: Charon MVP

**Feature ID**: 001  
**Researcher**: AI Agent  
**Date**: 2026-03-01  
**Status**: Complete

---

## Purpose

This research document answers open technical questions that the Charon covenants define as requirements but do not resolve at the implementation level. Findings here inform the feature spec (`spec.md`) and subsequent implementation tasks. Each research area maps to a specific covenant requirement or architectural constraint.

---

## Questions to Answer

1. [x] What are the actual WSF REST API endpoints, response schemas, auth mechanism, and reliability characteristics?
2. [x] How does the Alexa Skills Kit expose device location data, and what are the implications for GPS-based origin inference?
3. [x] What is the realistic cold-start latency for a Python 3.12 Lambda at 256 MB, and does it fit the latency budget?
4. [x] What is the best approach for GPS proximity calculation across 17 WSF terminals?
5. [x] Which fuzzy matching library should be used for destination resolution?
6. [x] What is the S3 configuration loading pattern for cold-start + warm-invocation caching?
7. [x] What is the right CDK stack structure for Lambda + S3 + IAM + CloudWatch?
8. [x] What testing toolchain supports unit, integration, and e2e for an Alexa skill?

---

## Tech Stack Considerations

### Current Versions

| Component | Current Version | Notes |
|-----------|-----------------|-------|
| Python | 3.12+ | Lambda runtime, CDK app |
| AWS CDK | 2.x (Python) | Infrastructure as code |
| ask-sdk | 1.x | Alexa Skills Kit SDK for Python |
| boto3 | 1.x | AWS SDK (S3, CloudWatch) |
| rapidfuzz | 3.x | Fuzzy string matching |
| haversine | 2.9.x | GPS distance calculation |
| pytest | 8.x | Unit and integration testing |

### Versions Under Consideration

| Component | Version | Reason |
|-----------|---------|--------|
| rapidfuzz | 3.13+ | C++/Python hybrid with vectorized ops; 10-100x faster than thefuzz |
| haversine | 2.9.0 | Stable, production-ready, simple API |
| responses | 0.25+ | HTTP mocking for WSF API integration tests |

### Compatibility Notes

- Python 3.12 is the current Lambda runtime; 3.13 is not yet available on Lambda
- ask-sdk requires Python 3.7+ and is compatible with 3.12
- rapidfuzz has C extensions that must be compiled for the Lambda linux/x86_64 or linux/arm64 target; use Docker-based Lambda packaging or Lambda layers
- haversine is pure Python with no binary dependencies

---

## Research Areas

### Area 1: WSF REST API

**Question**: What are the actual WSF API endpoints, response schemas, authentication mechanism, rate limits, and reliability characteristics? Does the ~1500ms hard timeout from the arch covenant hold?

**Findings**:

The WSF REST API is hosted at `https://www.wsdot.wa.gov/ferries/api` and is organized into separate service APIs: Schedule, Vessels, Fares, and Terminals. Charon consumes the Schedule API.

**Authentication**: All endpoints require an API access code obtained by registering at the WSDOT Traveler API portal (`https://www.wsdot.wa.gov/traffic/api/`). The code is passed as a query parameter: `apiaccesscode={code}`. This is a public registration -- no user-level auth, no OAuth, no rate-limiting headers observed in documentation.

**Key Endpoints for Charon**:

| Endpoint | Path | Purpose |
|----------|------|---------|
| Schedule Today | `/Schedule/rest/scheduletoday/{DepartingTerminalID}/{ArrivingTerminalID}/{OnlyRemainingTimes}?apiaccesscode={code}` | Today's departures for a terminal pair. The `OnlyRemainingTimes` parameter (`true`/`false`) controls whether past departures are included. |
| Terminals | `/Schedule/rest/terminals/{TripDate}?apiaccesscode={code}` | All valid departing terminals for a given trip date. Returns terminal IDs and names. |
| Alerts | `/Schedule/rest/alerts?apiaccesscode={code}` | Active service alerts, cancellations, and disruptions. |
| Terminal Mates | `/Schedule/rest/terminalmates/{TripDate}/{TerminalID}?apiaccesscode={code}` | Valid arriving terminals for a given departing terminal and date. |
| Cache Flush Date | `/Schedule/rest/cacheflushdate` | Polling endpoint to detect when cached data should be refreshed. |
| Schedule (future) | `/Schedule/rest/schedule/{TripDate}/{DepartingTerminalID}/{ArrivingTerminalID}?apiaccesscode={code}` | Departure times for a specific date (needed for next-day continuation). |

**Schema Observations vs. API Covenant**:

The API covenant defines `DepartureObject`, `TerminalObject`, and `BulletinObject` schemas. The actual WSF API response structure needs validation against these. Key differences to validate during implementation:

- The WSF API uses numeric terminal IDs, not names. Charon's `terminals.json` must maintain the ID-to-name mapping.
- The `scheduletoday` endpoint accepts an `OnlyRemainingTimes` boolean, which is ideal for Charon's "only upcoming departures" requirement -- set to `true`.
- Alert data comes from `/alerts`, not a per-route alert endpoint. Charon must filter alerts by the relevant route after fetching.
- The actual response fields (e.g., `DepartingTime`, `ArrivingTime`, `VesselName`, `IsEastbound`) may differ from the covenant's idealized schema. A POC fetch should be done early to map the real response structure.

**Caching Behavior**: The WSF API documentation recommends using `/cacheflushdate` to coordinate local caching of terminal and route data (which changes infrequently). This aligns with Charon's S3 config approach -- terminal data is static and cacheable; departure times are always fetched live.

**Rate Limits**: No explicit rate limits documented. The API is public and appears designed for moderate consumer traffic. No throttling headers observed.

**Reliability**: The WSF API is a government service with no published SLA. Outages during system maintenance or heavy traffic are possible. The ~1500ms hard timeout is achievable under normal conditions based on typical government REST API response times, but should be validated with actual timing measurements during POC.

**Sources**:
- https://www.wsdot.wa.gov/ferries/api/schedule/documentation/rest.html
- https://www.wsdot.wa.gov/traffic/api/ (API key registration)

**Recommendation**: Register for a WSF API access code immediately. Execute a POC fetch against `/scheduletoday`, `/terminals`, and `/alerts` to validate actual response schemas and measure typical latency. Map the real response fields to Charon's internal data model. The `OnlyRemainingTimes=true` parameter is a significant simplification -- use it as the primary fetch pattern.

---

### Area 2: Alexa Skills Kit -- Device Location and GPS

**Question**: How does Alexa expose device location data? Can Charon get real-time GPS coordinates from the Alexa device for origin terminal inference?

**Findings**:

Alexa provides **two distinct location mechanisms**, and neither is exactly what the covenants assume:

**1. Device Address API** (`read::alexa:device:all:address`):
- Returns the **user-configured address** from the Alexa app settings, not real-time GPS.
- Provides street address, city, state, postal code, country.
- Available on all Alexa devices (Echo, Dot, Show, etc.).
- Requires explicit user permission grant through the Alexa app.
- The address is static until the user manually changes it in the app.

**2. Geolocation Interface** (`alexa::devices:all:geolocation:read`):
- Provides **real-time GPS coordinates** (latitude, longitude, accuracy in meters).
- Available via `ask_sdk_model.interfaces.geolocation` package.
- **Only available on mobile devices** (Alexa app on phones) and Echo Auto -- NOT on stationary Echo/Dot devices.
- Coordinates include accuracy metrics and a timestamp indicating freshness.
- Location sharing must be enabled by the user in the Alexa app.

**Implications for Charon's Origin Resolution (FR-origin.1, US-1.1)**:

The covenants describe GPS-based origin inference as the primary mechanism. In reality:

- **Echo Auto users** (the primary commuter use case): Geolocation interface provides real-time GPS. This is the ideal path.
- **Stationary Echo/Dot users** (at-home use): No real-time GPS. The Device Address API provides a configured home address, which can be geocoded to coordinates. However, this address is the user's home, not a ferry terminal -- so it will likely trigger the explicit origin prompt path (US-1.2) for users whose home is not near a terminal.
- **Alexa mobile app users**: Geolocation interface provides phone GPS. Works well.

**Recommended Architecture**:

```
1. Check if Geolocation interface is available and has fresh coordinates
   → If yes: use real-time GPS for origin inference (haversine distance)
   → If no: fall through to step 2
2. Check if Device Address is available
   → If yes: geocode the address to coordinates, then use haversine
   → If no: fall through to step 3
3. Prompt user for origin terminal by name (FR-origin.2)
```

This tiered approach maximizes the chance of silent origin resolution while gracefully degrading to the explicit prompt.

**Geocoding Consideration**: If using the Device Address API path, the address must be converted to GPS coordinates. Options:
- Include a small geocoding step using a free service (adds latency, ~200-500ms)
- Pre-geocode common WSF-area zip codes into the `terminals.json` config (preferred -- no runtime dependency)
- Skip geocoding entirely for Device Address and always prompt (simplest, least friction for commuters who use Echo Auto)

**Permission Flow**: The skill manifest must declare the required permission scope. Users grant permission through the Alexa app companion interface. If permission is not granted, the Geolocation/Address data will be absent and Charon falls through to the explicit prompt.

**Alexa Certification**: The skill must include a privacy policy URL. Device location data must only be used for the stated purpose (origin inference). The skill must handle gracefully when permission is not granted.

**Sources**:
- https://developer.amazon.com/en-US/docs/alexa/custom-skills/location-services-for-alexa-skills.html
- https://developer.amazon.com/en-US/docs/alexa/custom-skills/use-device-address.html
- https://alexa-skills-kit-python-sdk.readthedocs.io/en/latest/models/ask_sdk_model.interfaces.geolocation.html

**Recommendation**: Implement a tiered location strategy: Geolocation (real-time GPS) first, then fallback to explicit prompt. Skip the Device Address geocoding path for MVP -- it adds complexity, latency, and a geocoding dependency for marginal benefit. Stationary Echo users at home will typically be prompted for their origin, which is acceptable and aligns with US-1.2. Update the architecture to reflect that "GPS" in the covenants means the Geolocation interface, which is only available on mobile and Echo Auto devices.

---

### Area 3: AWS Lambda Python 3.12+ Runtime

**Question**: What is the realistic cold-start latency for a Python 3.12 Lambda at 256 MB memory? Does the ~500ms cold-start budget from the arch covenant hold?

**Findings**:

**Baseline Cold Start**: Python 3.12 Lambda at 256 MB memory typically cold-starts in **100-300ms** with optimized packaging. This is well within the arch covenant's ~500ms budget.

**Key Factors Affecting Cold Start**:

| Factor | Impact | Charon Relevance |
|--------|--------|------------------|
| Package size | 40-60% improvement at 10 MB vs 50 MB | Charon's deps (ask-sdk, rapidfuzz, haversine, boto3) should be ~15-25 MB |
| ARM64 (Graviton2) | 13-24% faster init vs x86 | Use ARM64 for Lambda |
| SnapStart | ~90% reduction (2000ms → 200ms) | Available for Python since Nov 2024; evaluate for post-beta |
| Memory | Higher memory = proportionally more CPU | 256 MB is appropriate for Charon's compute profile |

**Billing Change (Aug 2025)**: AWS made the INIT phase billable, increasing cold-start costs ~22x for some workloads. SnapStart or provisioned concurrency mitigates this.

**Warm Invocation**: Once warm, Lambda invocations skip the INIT phase entirely. Charon's S3 config is loaded once on cold start and reused via module-level variables on subsequent invocations, eliminating the ~100ms S3 read on warm paths.

**Timeout**: Lambda timeout is set to 8 seconds per the arch covenant. This provides a 5-second buffer beyond the 3-second user-facing target, accommodating cold start + WSF API fetch + variance.

**Sources**:
- https://www.agilesoftlabs.com/blog/2026/02/aws-lambda-cold-start-7-proven-fixes
- https://docs.aws.amazon.com/lambda/latest/dg/snapstart.html

**Recommendation**: The ~500ms cold-start budget is realistic and achievable with Python 3.12 at 256 MB on ARM64. For MVP, standard Lambda without SnapStart or provisioned concurrency is sufficient. Post-beta, evaluate SnapStart for further cold-start reduction and cost optimization. Package size should be minimized by excluding unnecessary dependencies (no numpy, no pandas, no ML libraries).

---

### Area 4: GPS Proximity Calculation

**Question**: What is the best approach for calculating GPS proximity between the user's device location and the 17 WSF terminals?

**Findings**:

**Haversine Formula**: The standard approach for great-circle distance between two GPS coordinates on Earth's surface. The `haversine` Python library (v2.9.0) provides a clean, production-ready implementation.

```python
from haversine import haversine, Unit

device = (47.6062, -122.3321)  # lat, lon
terminal = (47.6023, -122.3392)  # Colman Dock

distance_km = haversine(device, terminal, unit=Unit.KILOMETERS)
```

**Accuracy**: The haversine formula assumes a perfect sphere, yielding errors of ~0.3% compared to the WGS-84 ellipsoid. For distances under 50 km (all WSF terminal proximity checks), the error is negligible -- well under 100 meters.

**Performance**: A single haversine calculation takes ~1 microsecond. Checking proximity against all 17 terminals takes ~17 microseconds -- negligible within the ~10ms origin resolution budget.

**Proximity Radius Considerations for WSF Terminals**:

Geographically close terminals that need careful radius tuning:

| Cluster | Terminals | Approximate Distance |
|---------|-----------|---------------------|
| Seattle area | Colman Dock, Fauntleroy | ~10 km apart |
| Vashon triangle | Vashon, Fauntleroy, Southworth | Vashon-Fauntleroy ~4 km, Vashon-Southworth ~6 km |
| San Juan Islands | Friday Harbor, Orcas, Lopez, Shaw | 8-20 km apart (water distance) |
| Point Defiance/Tahlequah | Point Defiance, Tahlequah | ~5 km (across Narrows) |

**Recommended Radius Strategy**: A default radius of 3-5 km works for most terminals. Terminals in tight clusters (Vashon triangle, San Juan Islands) should use smaller radii (1.5-2.5 km) to avoid overlap. The `terminals.json` config allows per-terminal radius configuration.

**Alternative Considered**: `geopy` library with Vincenty/geodesic distance (higher accuracy on the WGS-84 ellipsoid). Not needed -- haversine accuracy is more than sufficient for terminal proximity at these distances, and `geopy` adds a heavier dependency.

**Sources**:
- https://pypi.org/project/haversine/

**Recommendation**: Use the `haversine` library with per-terminal configurable radius values in `terminals.json`. Default radius of 3 km for most terminals, reduced to 1.5-2 km for clustered terminals (Vashon triangle, San Juan Islands). When multiple terminals fall within radius, select the nearest by distance (US-1.1 acceptance criteria).

---

### Area 5: Fuzzy Matching for Destination Resolution

**Question**: Which fuzzy matching library should Charon use? What confidence threshold strategy supports silent resolution for the ~25+ colloquial variants?

**Findings**:

**Library Comparison**:

| Library | Performance | Architecture | Maintenance |
|---------|-------------|-------------|-------------|
| **rapidfuzz** | 10-100x faster than thefuzz | C++/Python hybrid with vectorized ops | Active (8.6/10 activity score, commits through Jan 2026) |
| **thefuzz** | Baseline (pure Python) | Pure Python, no C extensions | Low activity (4.2/10) |
| **difflib** | Comparable to thefuzz | Python stdlib, no install needed | Stable, no updates needed |

**rapidfuzz** is the clear choice for production use. Its C++ backend makes matching effectively instantaneous for Charon's small vocabulary (~25 colloquial entries across 17 terminals).

**Matching Strategy**:

Charon's destination resolution operates on a very small vocabulary (~25-30 colloquial mappings). This changes the matching strategy significantly compared to large-corpus fuzzy search:

1. **Exact dictionary lookup first**: Check `colloquial-names.json` for an exact match (case-insensitive). This covers the most common inputs ("seattle", "bainbridge", "bremerton") with zero fuzzy matching overhead.
2. **Fuzzy fallback**: If no exact match, use `rapidfuzz.process.extractOne()` against the combined set of official terminal names and colloquial entries. This catches minor typos and ASR (automatic speech recognition) variations.
3. **Confidence threshold**: A score of ≥85 (out of 100) for silent resolution; below 85 triggers the named error path (US-2.2).

**Why 85 Threshold**: Alexa's ASR (automatic speech recognition) introduces variability in how spoken terminal names are transcribed. Common ASR errors include:
- "Colman" → "Coleman" (score ~90, should resolve)
- "Mukilteo" → "Muckilteo" (score ~88, should resolve)
- "Bainbridge" → "Bane Bridge" (score ~70, should NOT resolve -- triggers error)
- Random noise → (score <50, should NOT resolve)

The 85 threshold is conservative enough to avoid false positives while accommodating minor ASR transcription errors. It should be tunable via configuration.

**Sources**:
- https://pypi.org/project/RapidFuzz/
- https://www.libhunt.com/compare-RapidFuzz-vs-thefuzz

**Recommendation**: Use `rapidfuzz` with a two-tier strategy: exact dictionary lookup from `colloquial-names.json`, then fuzzy fallback with a configurable threshold (default 85). The threshold should be stored in config (not hardcoded) to allow tuning based on beta feedback. `AMAZON.SearchQuery` slot type in the Alexa model captures free-form text for the destination input.

---

### Area 6: S3 Configuration Approach

**Question**: What is the optimal schema and loading pattern for `terminals.json` and `colloquial-names.json`?

**Findings**:

**Schema: `terminals.json`** (per storage covenant STR-S3-2):

```json
[
  {
    "terminal_id": 7,
    "name": "Colman Dock",
    "lat": 47.6023,
    "lon": -122.3392,
    "radius_km": 3.0
  },
  {
    "terminal_id": 3,
    "name": "Bainbridge Island Terminal",
    "lat": 47.6234,
    "lon": -122.5107,
    "radius_km": 3.0
  }
]
```

The `terminal_id` field is the WSF API's numeric identifier, used in API calls. The `name` is the official WSF terminal name used in spoken output.

**Schema: `colloquial-names.json`** (per storage covenant STR-S3-3):

```json
{
  "seattle": {"terminal_name": "Colman Dock", "confidence": 1.0},
  "bainbridge": {"terminal_name": "Bainbridge Island Terminal", "confidence": 1.0},
  "bremerton": {"terminal_name": "Bremerton Terminal", "confidence": 1.0},
  "west seattle": {"terminal_name": "Fauntleroy Terminal", "confidence": 0.95},
  "tacoma": {"terminal_name": "Point Defiance Terminal", "confidence": 0.90},
  "san juan": {"terminal_name": "Friday Harbor Terminal", "confidence": 0.90}
}
```

Keys are lowercase. The `confidence` field represents how strong the colloquial-to-official mapping is -- entries with confidence ≥ 0.85 can be resolved silently; lower-confidence entries may require the fuzzy matching fallback.

**Loading Pattern** (per arch covenant Section 7, storage covenant STR-MEM-1):

```python
_terminals_cache: list[dict] | None = None
_colloquial_cache: dict[str, dict] | None = None

def _load_config():
    global _terminals_cache, _colloquial_cache
    if _terminals_cache is None:
        s3 = boto3.client("s3")
        bucket = os.environ["CONFIG_BUCKET"]
        _terminals_cache = json.loads(
            s3.get_object(Bucket=bucket, Key="terminals.json")["Body"].read()
        )
        _colloquial_cache = json.loads(
            s3.get_object(Bucket=bucket, Key="colloquial-names.json")["Body"].read()
        )
```

Module-level globals are initialized on cold start and persist across warm invocations within the same Lambda execution environment. This eliminates S3 reads on warm invocations (saving ~100ms per request). The cache is implicitly refreshed on the next cold start, which picks up any S3 file changes.

**Update Strategy**: Upload new JSON file to S3 → next cold start picks up changes → no redeployment needed. S3 versioning provides rollback capability and audit trail.

**Recommendation**: Use the schemas above. Module-level caching is the standard Lambda pattern and aligns with the storage covenant. No TTL-based cache invalidation is needed for MVP -- cold-start refresh is sufficient since terminal data changes very rarely (new terminals are built over years, not days).

---

### Area 7: AWS CDK (Python)

**Question**: What is the right CDK stack structure for Charon's Lambda + S3 + IAM + CloudWatch infrastructure?

**Findings**:

**Stack Structure**: A single CDK stack per environment (dev, beta, prod), per the arch covenant Section 10. The stack contains:

| Resource | CDK Construct | Notes |
|----------|--------------|-------|
| Lambda function | `aws_lambda.Function` | Python 3.12, ARM64, 256 MB, 8s timeout |
| S3 config bucket | `aws_s3.Bucket` | Versioned, AES-256 encrypted, restricted access |
| IAM role | Auto-created by CDK | Least privilege: S3 GetObject, CloudWatch write |
| CloudWatch log group | Auto-created by CDK | Retention policy configured |
| CloudWatch alarms | `aws_cloudwatch.Alarm` | Error rate, latency thresholds (post-beta) |

**CDK App Structure**:

```
cdk/
├── app.py              # CDK app entry point
├── cdk.json            # CDK configuration
├── requirements.txt    # CDK dependencies
└── stacks/
    └── charon_stack.py # Single stack definition
```

**Environment Parameterization**: Use CDK context or environment variables to differentiate dev/beta/prod:
- Bucket name: `charon-config-{env}`
- Lambda function name: `charon-{env}`
- CloudWatch namespace: `Charon/{env}`

**Alexa Skill Definition**: The Alexa skill model (intents, slots, invocation name) is defined separately via ASK CLI, not CDK. CDK manages the Lambda backend; ASK CLI manages the Alexa-facing configuration and links them via the Lambda ARN.

**Deployment Pipeline**: GitHub Actions runs CDK synth → deploy. The pipeline can deploy to dev automatically, with manual approval gates for beta and prod.

**Recommendation**: Single `CharonStack` per environment. Use L2 constructs for sensible defaults. Keep the CDK app minimal -- Charon's infrastructure is intentionally simple (no API Gateway, no DynamoDB, no VPC). The Alexa skill definition lives in a separate `skill/` directory managed by ASK CLI.

---

### Area 8: Testing Toolchain

**Question**: What testing toolchain supports the test covenant's pyramid (unit → integration → e2e)?

**Findings**:

**Unit Tests (pytest)**:

- Framework: `pytest` with `pytest-cov` for coverage reporting
- Targets: OriginResolver, DestinationResolver, DepartureReadoutBuilder, ErrorHandler, SessionController
- Coverage target: ≥80% (per test covenant)
- Mocking: `unittest.mock` for S3 client, `pytest` fixtures for terminal/colloquial config data
- No external dependencies: all unit tests run against in-memory data

**Integration Tests (pytest + responses)**:

- Framework: `pytest` with `responses` library for HTTP mocking
- `responses` is preferred over `httpx-mock` because Charon uses `requests`/`urllib3` (via boto3) for WSF API calls, not httpx
- Targets: Full session flow with mocked WSF API responses
- Coverage: 100% of WSF API endpoints (Schedule, Terminals, Alerts) with success, timeout, and error paths
- Coverage: 100% of error types produce spoken responses

**E2E Tests (ASK CLI)**:

- `ask dialog` or `ask simulate` for end-to-end skill invocation testing
- Validates the full Alexa-to-Lambda-to-WSF flow
- Manual beta tester spot-checks supplement automated E2E
- ASK CLI can simulate different device types and permissions

**Test Structure**:

```
tests/
├── unit/
│   ├── test_origin_resolver.py
│   ├── test_destination_resolver.py
│   ├── test_readout_builder.py
│   ├── test_error_handler.py
│   └── test_session_controller.py
├── integration/
│   ├── test_wsf_api.py
│   ├── test_session_flow.py
│   └── conftest.py          # Shared WSF API mocks
└── e2e/
    └── test_skill_simulate.py
```

**CI Integration**: pytest runs in GitHub Actions on every push. Unit + integration tests must pass before CDK deploy. E2E tests run post-deploy against the dev environment.

**Recommendation**: Use `pytest` + `responses` for the core test suite. `responses` is lightweight, well-maintained, and supports the synchronous HTTP mocking needed for WSF API integration tests. ASK CLI `simulate` provides basic E2E coverage; manual beta testing provides real-world validation.

---

## Risks Identified

| Risk | Likelihood | Impact | Mitigation |
|------|------------|--------|------------|
| WSF API response schema differs from covenant assumptions | High | Medium | POC fetch early; map real fields before building data model |
| Alexa Geolocation only available on mobile/Echo Auto, not stationary Echo | Confirmed | Medium | Tiered location strategy: Geolocation → explicit prompt. Most commuter value is Echo Auto users. |
| WSF API has no published SLA or rate limits | Medium | Medium | Hard timeout at ~1500ms; honest error on any failure; monitor API health via CloudWatch |
| rapidfuzz C extension requires Lambda-compatible binary | Medium | Low | Use Docker-based packaging (`--platform linux/arm64`) or Lambda layer |
| AMAZON.SearchQuery slot captures free-form text with ASR noise | Medium | Medium | Two-tier matching (exact dict → fuzzy fallback) with tunable confidence threshold |
| Cold start billing increase (Aug 2025) raises costs | Low | Low | Monitor cost; evaluate SnapStart post-beta |

---

## Recommendations

### Recommended Approach

1. **Location strategy**: Tiered approach -- Geolocation interface (real-time GPS) for Echo Auto and mobile app users, explicit origin prompt for stationary devices. Skip Device Address geocoding for MVP.
2. **WSF API integration**: Use `/scheduletoday` with `OnlyRemainingTimes=true` as the primary endpoint. `/schedule/{TripDate}` for next-day continuation. `/alerts` for service alerts (filter by route client-side).
3. **Fuzzy matching**: `rapidfuzz` with exact-dictionary-first strategy. Configurable confidence threshold (default 85).
4. **GPS proximity**: `haversine` library with per-terminal configurable radii in `terminals.json`.
5. **Lambda runtime**: Python 3.12 on ARM64 (Graviton2) at 256 MB. No SnapStart or provisioned concurrency for MVP.
6. **Infrastructure**: Single CDK stack per environment. Alexa skill model via ASK CLI.
7. **Testing**: pytest + responses for unit/integration; ASK CLI simulate for E2E.

### Alternatives Considered

| Alternative | Pros | Cons | Why Not Chosen |
|-------------|------|------|----------------|
| Device Address API + geocoding for origin | Works on stationary Echo devices | Adds latency (~200-500ms), adds geocoding dependency, address is home not terminal | Marginal benefit; explicit prompt is cleaner for stationary devices |
| thefuzz for fuzzy matching | Pure Python, no C extension packaging | 10-100x slower than rapidfuzz; lower maintenance activity | Performance matters for Lambda cold start; rapidfuzz is strictly better |
| difflib for fuzzy matching | Stdlib, no install needed | No built-in scoring/threshold; limited algorithm options | rapidfuzz provides richer matching API and better accuracy |
| geopy for GPS distance | Higher accuracy (WGS-84 ellipsoid) | Heavier dependency; accuracy difference negligible at <50 km | haversine is sufficient and simpler |
| httpx + httpx-mock for WSF API | Modern async HTTP client | Overkill for 1-2 synchronous API calls; ask-sdk uses sync model | responses library is simpler and matches the synchronous architecture |
| Provisioned concurrency for MVP | Eliminates cold start entirely | Adds cost (~$15-30/mo at low traffic); premature optimization | Evaluate post-beta based on usage patterns |

---

## Action Items

- [x] Document research findings (this file)
- [ ] Register for WSF API access code at https://www.wsdot.wa.gov/traffic/api/
- [ ] Execute POC fetch against `/scheduletoday`, `/terminals`, and `/alerts` to validate schemas
- [ ] Validate Alexa Geolocation interface availability on Echo Auto via ASK developer console
- [ ] Update feature spec with findings (particularly the tiered location strategy)
- [ ] Build `terminals.json` seed data with GPS coordinates and radii for all 17 WSF terminals
- [ ] Build `colloquial-names.json` seed data from experience covenant vocabulary

---

## References

- WSF Schedule API docs: https://www.wsdot.wa.gov/ferries/api/schedule/documentation/rest.html
- WSDOT Traveler API registration: https://www.wsdot.wa.gov/traffic/api/
- Alexa Location Services: https://developer.amazon.com/en-US/docs/alexa/custom-skills/location-services-for-alexa-skills.html
- Alexa Device Address API: https://developer.amazon.com/en-US/docs/alexa/custom-skills/use-device-address.html
- ask-sdk Geolocation: https://alexa-skills-kit-python-sdk.readthedocs.io/en/latest/models/ask_sdk_model.interfaces.geolocation.html
- rapidfuzz: https://pypi.org/project/RapidFuzz/
- haversine: https://pypi.org/project/haversine/
- AWS Lambda SnapStart: https://docs.aws.amazon.com/lambda/latest/dg/snapstart.html
- AWS CDK Python: https://docs.aws.amazon.com/cdk/v2/guide/work-with-cdk-python.html
