# Bug Fix Planning

This directory contains fix-level planning documents for systematic bug resolution. It augments the core 15-covenant chain with a structured approach to investigating, fixing, and preventing regressions.

## When to Use Fix Planning

Use this structure when:
- The bug is complex or affects multiple components
- Root cause analysis is needed before implementing a fix
- The fix requires changes across multiple files or layers
- Regression testing needs careful planning
- The bug has compliance or security implications

**Do NOT use** for:
- Trivial one-line fixes (use standard git workflow)
- Typos or cosmetic issues (direct fix)
- Issues already understood with obvious solutions

---

## Directory Structure

```
fixes/
├── README.md              # This file
├── _templates/            # Reusable templates
│   ├── fix-spec.md
│   ├── investigation.md
│   ├── plan.md
│   └── tasks.md
└── NNN-bug-description/   # Fix-specific folders
    ├── spec.md            # Fix specification
    ├── investigation.md   # Root cause analysis
    ├── plan.md            # Implementation plan
    └── tasks.md           # Task breakdown
```

---

## Bug Fix Workflow

### 1. Create Fix Folder

```bash
mkdir specs/fixes/001-descriptive-bug-name
```

Use sequential numbering (001, 002, etc.) for ordering.

### 2. Document the Bug (Fix Spec)

Copy `_templates/fix-spec.md` and fill in:
- Bug description and symptoms
- Reproduction steps
- Affected user stories/requirements
- Impact assessment
- Regression test requirements

### 3. Investigate Root Cause

Copy `_templates/investigation.md` and document:
- Symptoms and observations
- Reproduction analysis
- Root cause identification
- Related code paths
- Impact on other components

### 4. Create Fix Plan

Copy `_templates/plan.md` and define:
- Fix approach and alternatives considered
- Implementation phases
- Testing strategy
- Rollback plan

### 5. Break Down Tasks

Copy `_templates/tasks.md` and create:
- Task list for the fix
- Test cases for regression prevention
- Documentation updates

### 6. Implement

Execute tasks in order:
1. Write regression test (should fail initially)
2. Implement the fix
3. Verify regression test passes
4. Run full test suite
5. Update documentation

### 7. Complete

When fix is verified:
1. Update `8-as-built-spec.md` if implementation changed
2. Archive or remove fix folder
3. Merge to main branch

---

## Relationship to Core Specs

Bug fixes must maintain spec compliance:

| Covenant | Fix Planning Role |
|----------|------------------|
| `covenants/2-stories.md` | Identify affected stories |
| `covenants/7-api.md` | Verify API behavior matches spec |
| `covenants/8-storage.md` | Check data integrity |
| `covenants/9-as-built.md` | Update if implementation changes |
| `covenants/10-test.md` | Add regression test cases |
| `covenants/11-security.md` | Document security implications |

---

## Example: Fixing a Sync Issue

```
fixes/
└── 003-data-not-syncing/
    ├── spec.md           # Bug: data not syncing to external system
    ├── investigation.md  # Root cause: race condition in async handler
    ├── plan.md           # Fix: add mutex lock, retry logic
    └── tasks.md          # Task breakdown

# spec.md excerpt
## Bug Description
Data created via API is not consistently synced to the external 
system, causing users to see stale data intermittently.

## Affected Stories
- US-X.X: [Feature] (core functionality broken)
- US-X.Y: [Related Feature] (incorrect status displayed)

## Impact
- Severity: High
- Customer Impact: Users see inconsistent data
- Workaround: Manual sync via admin console
```

---

## Tips

1. **Always write a failing test first** — This proves the bug exists and prevents regression
2. **Document the root cause** — Future developers will thank you
3. **Check for similar bugs** — The same root cause may affect other areas
4. **Update specs if needed** — If the fix reveals a spec gap, update the spec
5. **Keep fix folders temporary** — Archive or remove after merge

---

## Templates

See `_templates/` for starter templates:
- `fix-spec.md` — Bug description and requirements
- `investigation.md` — Root cause analysis
- `plan.md` — Implementation plan
- `tasks.md` — Task breakdown

Copy templates to your fix folder and customize.
