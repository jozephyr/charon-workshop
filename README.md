# Charon

A voice-driven Alexa skill that gives Washington State Ferry commuters instant access to upcoming departure times. Invoke, state your destination, hear up to three departures with inline service alerts — session ends. No accounts, no menus, no friction.

---

## Overview

Charon connects directly to the [Washington State Ferries REST API](https://www.wsdot.wa.gov/traffic/api/) on every request, never caches schedule data, and always speaks an honest error if anything goes wrong. The entire skill runs in a single Lambda function reading configuration from S3.

**Canonical session flow:**

```
User: "Alexa, open Charon."
Charon: "Where are you headed?"
User: "Bainbridge."
Charon: "Heading to Bainbridge Island. Next ferries are 2:15 PM on time,
          3:20 PM delayed 30 minutes, 4:35 PM on time."
[Session ends automatically — no follow-up window]
```

---

## Architecture

### Infrastructure (AWS)

| Resource | Details |
|----------|---------|
| AWS Lambda | Python 3.12, ARM64, 256 MB, 8 s timeout |
| S3 Config Bucket | `charon-config-{env}` — versioned, AES-256 encrypted, Lambda-only access |
| CloudWatch | Namespace `Charon` — latency, error rate, completion metrics + alarms |
| IAM | Least-privilege role: `s3:GetObject` + CloudWatch write only |

### Six Core Components

| Component | Responsibility |
|-----------|---------------|
| **OriginResolver** | Reads device GPS from Alexa context; resolves nearest WSF terminal within radius using haversine distance; falls through to explicit prompt when GPS unavailable |
| **DestinationResolver** | Two-tier matching: exact dictionary lookup from `colloquial-names.json`, then `rapidfuzz` fuzzy match with ≥85 confidence threshold |
| **WSFOperator** | Fetches live departures and service alerts from the WSF REST API with a ~1 500 ms hard timeout; implements the `FerryOperator` protocol for extensibility |
| **DepartureReadoutBuilder** | Formats up to 3 departures in 12-hour AM/PM natural speech with inline alert status; handles next-day continuation when 0 sailings remain today |
| **SessionController** | State machine enforcing canonical flow (Origin → Destination → Readout → End); sets `shouldEndSession=true` on all final responses |
| **ErrorHandler** | Maps all 5 error types to distinct spoken messages; guarantees zero silent failures |

### Data Flow

```
Alexa → SessionController
      → OriginResolver    (GPS resolve | explicit prompt)
      → DestinationResolver (fuzzy match | named error)
      → WSFOperator       (departures + alerts from WSF API)
      → DepartureReadoutBuilder (formatted speech)
      ← Response (speech + shouldEndSession=true)

Error at any step → ErrorHandler → spoken error → session end
```

### Latency Budget (target ≤ 3 000 ms)

| Phase | Budget |
|-------|--------|
| Alexa platform overhead | ~500 ms |
| Lambda cold start (ARM64) | ~500 ms |
| S3 config load (cold; cached on warm) | ~100 ms |
| Origin + destination resolution | ~20 ms |
| WSF API fetch (hard timeout) | ~1 500 ms |
| Readout formatting | ~10 ms |
| Buffer | ~370 ms |

---

## Prerequisites

| Requirement | Notes |
|-------------|-------|
| Python 3.12+ | `python3 --version` |
| AWS account | CDK bootstrap required (`cdk bootstrap`) |
| AWS CDK v2 | `npm install -g aws-cdk` |
| ASK CLI | `npm install -g ask-cli` then `ask configure` |
| WSF API key | Register at https://www.wsdot.wa.gov/traffic/api/ |

---

## Local Development Setup

```bash
# 1. Clone the repository
git clone <repo-url>
cd charon

# 2. Create and activate a virtual environment
python3.12 -m venv .venv
source .venv/bin/activate

# 3. Install runtime + dev dependencies
pip install -r requirements-dev.txt

# 4. Set required environment variables (for local testing)
export CONFIG_BUCKET=charon-config-dev
export WSF_API_KEY=<your-wsf-api-key>
export ENVIRONMENT=dev
```

---

## Running Tests

```bash
# All unit tests with coverage (≥80% enforced)
pytest tests/unit/ --cov=src/charon --cov-report=term-missing

# Integration tests (mocked WSF API via `responses` — no live network calls)
pytest tests/integration/ -m "not e2e" -v

# Unit + integration together (excludes E2E)
pytest -m "not e2e" -v

# E2E smoke tests (requires a live dev deployment and ASK CLI configured)
pytest tests/e2e/ -m e2e -v
```

---

## Deployment

### 1. Bootstrap CDK (one-time per AWS account/region)

```bash
cdk bootstrap aws://<account-id>/us-west-2
```

### 2. Deploy the CDK stack (Lambda + S3 + IAM + CloudWatch)

```bash
cd cdk
pip install -r requirements.txt
cdk deploy --context env=dev
```

After deploy, note the Lambda ARN from the CloudFormation output — you will need it for the Alexa skill.

### 3. Upload configuration files to S3

```bash
aws s3 cp config/terminals.json s3://charon-config-dev/terminals.json
aws s3 cp config/colloquial-names.json s3://charon-config-dev/colloquial-names.json
```

### 4. Set the WSF API key in the Lambda environment

> Never commit your API key. Update the placeholder value set by CDK:

```bash
aws lambda update-function-configuration \
  --function-name charon-dev \
  --environment "Variables={CONFIG_BUCKET=charon-config-dev,WSF_API_KEY=<your-key>,ENVIRONMENT=dev}"
```

### 5. Deploy the Alexa skill via ASK CLI

```bash
# From the project root
ask deploy --target skill-metadata
ask deploy --target interaction-model
```

Link the Lambda function ARN to the skill endpoint in the Alexa Developer Console under **Endpoint** settings.

### 6. Test in the Alexa simulator

Open the Alexa Developer Console → **Test** tab → enable skill testing → invoke `"open charon"`.

---

## Environment Variables

| Variable | Description | Example |
|----------|-------------|---------|
| `CONFIG_BUCKET` | S3 bucket name for terminal and colloquial-name config | `charon-config-dev` |
| `WSF_API_KEY` | WSF REST API access code (register at WSDOT) | `abc123` |
| `ENVIRONMENT` | Deployment environment tag emitted in CloudWatch metrics | `dev`, `beta`, `prod` |
| `WSF_API_BASE_URL` | WSF API base URL (override for testing) | `https://www.wsdot.wa.gov/ferries/api` |
| `LOG_LEVEL` | Python log level | `INFO` |

---

## Directory Structure

```
charon/
├── .github/
│   └── workflows/
│       └── ci.yml              # CI pipeline: lint → type → unit → integration → cdk synth
├── cdk/
│   ├── app.py                  # CDK application entry point
│   ├── cdk.json                # CDK CLI configuration
│   ├── requirements.txt        # CDK Python dependencies
│   └── stacks/
│       └── charon_stack.py     # CharonStack: Lambda, S3, IAM, CloudWatch, alarms
├── config/
│   ├── terminals.json          # 18 WSF terminals with GPS coordinates and proximity radii
│   └── colloquial-names.json   # 36+ colloquial-to-official terminal name mappings
├── skill/
│   ├── skill.json              # Alexa skill manifest (invocation name, permissions)
│   └── interactionModels/
│       └── custom/
│           └── en-US.json      # Intent model: GetDeparturesIntent + built-in intents
├── src/
│   └── charon/
│       ├── handler.py          # Lambda entry point; ASK SDK SkillBuilder wiring
│       ├── config.py           # S3 config loader with cold-start caching
│       ├── models.py           # Internal data models: DepartureResult, Alert, Terminal
│       ├── errors.py           # Error types enum and spoken message templates
│       ├── readout.py          # DepartureReadoutBuilder: spoken departure formatting
│       ├── session.py          # SessionController: canonical flow state machine
│       ├── logging.py          # StructuredLogger: JSON logs with no-PII policy
│       ├── metrics.py          # CloudWatch metric emission
│       ├── handlers/           # ASK SDK intent handlers (one per intent type)
│       ├── operators/
│       │   ├── protocol.py     # FerryOperator Protocol interface
│       │   └── wsf.py          # WSFOperator: WSF REST API client
│       └── resolvers/
│           ├── origin.py       # OriginResolver: GPS → nearest terminal
│           └── destination.py  # DestinationResolver: fuzzy terminal name matching
├── tests/
│   ├── conftest.py             # Shared top-level fixtures
│   ├── unit/                   # Fast, isolated unit tests (≥80% coverage enforced)
│   ├── integration/            # Session flow and WSF API tests (responses-mocked)
│   └── e2e/                    # ASK CLI simulate smoke tests (requires live deployment)
├── specs/
│   └── features/001-charon-mvp/  # Spec, research, plan, and tasks for the MVP
├── requirements.txt            # Runtime dependencies (pinned)
├── requirements-dev.txt        # Dev/test dependencies (pinned)
└── pyproject.toml              # Tool configuration: ruff, mypy, pytest, coverage
```

---

## CI/CD Pipeline

The `.github/workflows/ci.yml` pipeline runs on every push and pull request with five sequential quality gates:

| Gate | Tool | Failure stops? |
|------|------|---------------|
| Lint | `ruff check` + `ruff format --check` | Yes |
| Type check | `mypy src/` | Yes |
| Unit tests | `pytest tests/unit/` (≥80% coverage) | Yes |
| Integration tests | `pytest tests/integration/` (mocked) | Yes |
| CDK synth | `cdk synth --context env=dev` | Yes |

No actual deployment occurs in CI. The `ci-pass` job aggregates all gate results and is the required status check to configure in branch protection rules.

---

## Privacy

- **GPS coordinates** are transient — read from Alexa context, used for origin resolution, discarded immediately. Never persisted, never logged.
- **CloudWatch logs** contain only: `session_id`, `timestamp`, `phase`, `origin_terminal`, `destination_terminal`, `error_type`, `latency_ms`, `session_outcome`. No user voice input, no GPS, no PII.
- **Session state** is not maintained between invocations. Re-invocation is required for each new query.

---

## Rollback

| Layer | How |
|-------|-----|
| Lambda code | `cdk deploy` with previous commit; or Lambda version aliases |
| Config data | `aws s3 cp s3://charon-config-dev/terminals.json?versionId=<id> …` (S3 versioning enabled) |
| Infrastructure | `cdk deploy` from previous CDK revision (CloudFormation change sets) |
| Alexa skill | ASK CLI re-deploy of previous interaction model version |

---

## Governance

This project is governed by the [zeph](https://zeph.example.com) covenant system. All product requirements, architecture decisions, security controls, and test cases are maintained in encrypted covenant files under `/.zeph/covenants/`. Covenant files may only be modified through the zeph MCP interface — direct file editing is prohibited.

See [AGENTS.md](AGENTS.md) for AI agent instructions and the covenant workflow.
