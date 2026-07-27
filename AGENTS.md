# AI Agent Instructions for [PROJECT_NAME]

This repository is governed by [{zeph}](https://zeph.example.com).

---

## ⚠️ MANDATORY: Load Constitution Before Any Work

**Every agent session MUST start by loading the project constitution from zeph.**

This ensures:
- All agents operate under the same immutable governance rules
- No agent can bypass the covenant-before-implementation principle
- Security controls and constraints are always understood
- Traceability requirements are clear
- Multi-tenant isolation rules are enforced

**Agent Protocol:**
1. **On session start**: Read the `zeph://constitution` resource (preferred) or invoke the `onboard` prompt for full governance context including project briefing
2. **Parse the response**: Review both the constitution and this AGENTS.md file
3. **Understand governance**: Confirm which constraints apply to your task
4. **Proceed only after**: You have verified governance context

**Critical**: If the constitution resource cannot be loaded, **do not proceed** with implementation. Contact your admin.

---

## Covenant Governance

This project uses the {zeph} covenant chain to maintain authoritative product knowledge. All covenants are encrypted in `/.zeph/covenants/` and can only be read or modified through {zeph}. The project constitution is encrypted at `/.zeph/constitution.zeph` — connect to {zeph} via MCP and read the `zeph://constitution` resource to load the full governance rules.

**Key principle**: Only {zeph} may create, modify, or decode covenant files. All covenant modifications flow through {zeph}'s agentic interface.

---

## Connecting to {zeph}

To access covenant context during development, connect to the {zeph} MCP server:

1. Obtain an API key from your project admin or the {zeph} dashboard
2. Add to your IDE's MCP configuration:

```json
{
  "mcpServers": {
    "zeph": {
      "url": "[MCP_ENDPOINT_URL]",
      "headers": { "X-API-Key": "<your-api-key>" }
    }
  }
}
```

3. Read the `zeph://constitution` resource to load the full project governance rules — or invoke the `onboard` prompt for a guided session start including project briefing
4. Read `zeph://project/briefing` for a quick orientation to the project

---

## Project Overview

**[PROJECT_NAME]** is [PROJECT_DESCRIPTION], governed by {zeph}'s covenant system.

**Tech Stack**:
- Backend: [BACKEND_LANGUAGE] [VERSION]+, [BACKEND_FRAMEWORK]
- Frontend: [FRONTEND_FRAMEWORK], [FRONTEND_LANGUAGE], [UI_LIBRARY]
- Auth: [AUTH_PROVIDER] [(PROTOCOL)]
- Metadata: [DATABASE]
- Covenant Content: Governed repos (`/.zeph/covenants/`) — encrypted JSON (`.zeph` files)
- Infrastructure: [INFRASTRUCTURE_TOOLS]
[OTHER COMPONENTS THAT MADE SENSE FOR YOUR PROJECT]

---

## Development Workflow

### 1. Spec First

Before implementing non-trivial changes, create an iterative spec in `/.spec/` (plain markdown). Use {zeph}'s MCP tools to pull covenant context while writing the spec:

- `get_covenant_context` — find relevant covenant sections for the file/change
- `query_covenant` — retrieve a specific covenant by type
- `query_covenant_items` — query items within a covenant (stories, requirements, etc.)
- `get_covenant_item` — retrieve a single item by ID for detailed acceptance criteria
- `get_knowledge` — search the knowledge base for implementation patterns

The spec distills covenant knowledge into a self-contained implementation brief.

### 2. Implement from Spec

Work from the spec during implementation. The spec is your primary context — it contains the distilled covenant knowledge. MCP is available for ad-hoc lookups but is not needed for the primary workflow.

### 3. Validate Before Push

Optionally call `validate_against_covenant` via MCP to check alignment before pushing. This is a semantic validation (~5-10s) that checks whether code aligns with covenants.

### 4. Enforcement on PR

{zeph} automatically checks PRs against covenants and posts structured feedback with remediation steps. If enforcement fails, your agent can call `get_enforcement_status` to get structured remediation actions.

---

## Before Making Changes

### Read Relevant Covenants

All covenants are encrypted — use {zeph}'s MCP tools to read them:

| If changing... | Query covenant... |
|----------------|-------------------|
| API endpoints | `query_covenant(covenant_type='api')` |
| Persistence | `query_covenant(covenant_type='storage')` |
| Business logic | `query_covenant(covenant_type='prd')`, `query_covenant(covenant_type='stories')` |
| UI/UX flows | `query_covenant(covenant_type='experience')`, `query_covenant(covenant_type='design')` |
| Architecture | `query_covenant(covenant_type='arch')` |
| Roadmap | `get_roadmap()` |
| Security | `query_covenant(covenant_type='security')` |
| Tests | `query_covenant(covenant_type='test')` |

### Check Constitution Constraints

- Does this change require a covenant update first? (Covenant-Before-Implementation)
- Does this change require a spec plan first?
- What security controls apply?
- What audit logging is required?
- Is tenant isolation (organization_id) enforced?
- Is covenant exclusivity preserved?

### Verify Traceability

```
Requirement (FR-X.X) → Story (US-X.X) → Implementation → Test (TC-X.X)
```

---

## Available MCP Resources

Resources are read-only, cacheable data. Your MCP client may auto-attach these as context.

| Resource | Purpose |
|----------|---------|
| `zeph://constitution` | Project governance rules (constitution content) |
| `zeph://covenants/{type}/schema` | Structural schema for a covenant type — required before proposing amendments |
| `zeph://covenants/{type}` | Current covenant content (decrypted JSON) |
| `zeph://project/briefing` | Project metadata, covenant health, active roadmap |

## Available MCP Prompts

Prompts are guided multi-step workflows.

| Prompt | Purpose |
|--------|---------|
| `onboard` | Full session initialization — loads constitution, governance rules, and project briefing |
| `amend_covenant` | Guided covenant amendment — loads schema + content, then instructs you to call `propose_covenant_change` |

## Available MCP Tools

| Tool | Purpose |
|------|---------|
| `get_constitution` | Load the project constitution and agent instructions |
| `get_project_briefing` | One-call project orientation (tech stack, covenant health, roadmap) |
| `get_covenant_context` | Find relevant covenant sections for a file or change |
| `query_covenant` | Retrieve a full covenant by type |
| `query_covenant_items` | Query items within a covenant |
| `get_covenant_item` | Retrieve a single item by ID |
| `get_knowledge` | Search the knowledge base |
| `get_roadmap` | Get prioritized roadmap items |
| `get_feedback` | Get feedback items with vote counts |
| `validate_against_covenant` | On-demand semantic validation against covenants |
| `check_covenant_freshness` | Check if cached covenant context is stale |
| `get_enforcement_status` | Get PR enforcement results with remediation steps |

---

## The 15-Covenant Chain

| # | Covenant | Content Model | Purpose |
|---|----------|---------------|---------|
| 0 | vision | document | Why are we building this? |
| 1 | prd | hybrid | What are the requirements? |
| 2 | stories | items | What should users be able to do? |
| 3 | experience | document | How does the user experience flow? |
| 4 | design | document | How should it look? |
| 5 | roadmap | items | What is the prioritized plan? |
| 6 | arch | document | How are components connected? |
| 7 | api | hybrid | What is the API contract? |
| 8 | storage | hybrid | What is the data/persistence model? |
| 9 | as-built | document | How was it actually implemented? |
| 10 | test | items | How do we verify correctness? |
| 11 | security | hybrid | What are the security controls? |
| 12 | compliance | hybrid | How do we prove compliance? |
| 13 | traceability | items | How do elements link across covenants? (computed) |
| 14 | feedback | items | What are users saying? |

---

## Files to Never Modify Without Approval

| File/Directory | Reason |
|----------------|--------|
| `/.zeph/` | Covenant files — only {zeph} may modify |
| `constitution.md` | Immutable governance document |
| `dist/` or `build/` | Generated build output |
| `*.lock` files | Lock files require explicit approval |

---

**Remember**: Read `zeph://constitution` for the full governance rules. This AGENTS.md provides discovery and quick reference; the constitution provides the complete constraints.

---

## Agent Pre-Flight Checklist

Before starting ANY task on [PROJECT_NAME], verify:

- [ ] Constitution loaded (read `zeph://constitution` resource or invoke `onboard` prompt)
- [ ] Constitution content cached or reviewed
- [ ] Security controls (Section 2 of constitution) understood
- [ ] Covenant-before-implementation principle acknowledged
- [ ] Tenant isolation requirements clear (organization_id scoping)
- [ ] Spec-based planning requirements confirmed (non-trivial changes only)
- [ ] Relevant covenants identified for this task
- [ ] No prohibited practices will be used (see constitution Section 6)

**Do not proceed without checking all items above.**

---
