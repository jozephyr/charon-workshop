# Feature Planning

This directory contains feature-level planning documents for incremental feature development. It augments the core 15-covenant chain with targeted feature planning.

## When to Use Feature Planning

Use this structure when:
- Developing a new feature that spans multiple user stories
- The feature requires research into evolving technologies
- You need granular task tracking with dependencies
- Multiple developers will work on the feature

**Do NOT use** for:
- Bug fixes (use `specs/fixes/` for complex bugs, standard git workflow for simple ones)
- Minor enhancements (update specs directly)
- Security patches (follow incident response)

---

## Directory Structure

```
specs/features/
├── README.md              # This file
├── _templates/            # Reusable templates
│   ├── feature-spec.md
│   ├── research.md
│   ├── plan.md
│   └── tasks.md
└── NNN-feature-name/      # Feature-specific folders
    ├── spec.md            # Feature specification
    ├── research.md        # Research findings (if needed)
    ├── plan.md            # Implementation plan
    └── tasks.md           # Task breakdown
```

---

## Feature Development Workflow

### 1. Create Feature Folder

```bash
mkdir specs/features/001-my-feature
```

Use sequential numbering (001, 002, etc.) for ordering.

### 2. Define Feature Spec

Copy `_templates/feature-spec.md` and fill in:
- Feature overview and goals
- Related user stories from `covenants/2-stories.md`
- Requirements traceability
- Security considerations
- API and database changes

### 3. Research (If Needed)

For features involving:
- New technologies or libraries
- Cloud services not yet used
- Integration with external systems

Copy `_templates/research.md` and document:
- Questions to answer
- Findings and recommendations
- Version compatibility

### 4. Create Implementation Plan

Copy `_templates/plan.md` and define:
- Prerequisites and dependencies
- Implementation phases (Database → Backend → Frontend)
- Validation checkpoints

### 5. Break Down Tasks

Copy `_templates/tasks.md` and create:
- Task list organized by user story
- Dependencies between tasks
- Parallel execution markers `[P]`
- Checkpoint validations

### 6. Implement

Execute tasks in order, respecting dependencies:
1. Update core specs first
2. Implement changes
3. Add tests
4. Mark tasks complete
5. Validate at checkpoints

### 7. Complete

When feature is done:
1. Update `covenants/9-as-built.md`
2. Archive or remove feature folder
3. Merge to main branch

---

## Relationship to Core Specs

Feature planning **augments** but does not replace the 15-covenant chain:

| Covenant | Feature Planning Role |
|----------|----------------------|
| `covenants/0-vision.md` | Features align with vision |
| `covenants/1-prd.md` | Feature maps to requirements |
| `covenants/2-stories.md` | Feature implements stories |
| `covenants/7-api.md` | Updated during implementation |
| `covenants/8-storage.md` | Updated during implementation |
| `covenants/9-as-built.md` | Updated when complete |
| `covenants/10-test.md` | Test cases added |
| `covenants/11-security.md` | Security controls documented |

---

## Example: Adding Multi-Factor Authentication

```
features/
└── 002-mfa-support/
    ├── spec.md       # MFA feature specification
    ├── research.md   # Auth Provider TOTP/SMS research
    ├── plan.md       # Implementation phases
    └── tasks.md      # Task breakdown

# spec.md excerpt
## Related Stories
- US-7.1: Secure Authentication (enhancement)
- New: US-7.6: MFA Enrollment
- New: US-7.7: MFA Verification

## Security Controls
- SEC-AUTH-005: Multi-factor authentication
- Maps to: AC-7, IA-2(1), CC6.1
```

---

## Tips

1. **Keep feature folders temporary** — Remove or archive after completion
2. **Link to core specs** — Don't duplicate content, reference spec files
3. **Use checkpoints** — Validate incrementally, not just at the end
4. **Update as you go** — Mark tasks complete immediately
5. **Coordinate with team** — Feature folders help parallel work

---

## Templates

See `_templates/` for starter templates:
- `feature-spec.md` — Feature specification
- `research.md` — Research documentation
- `plan.md` — Implementation plan
- `tasks.md` — Task breakdown

Copy templates to your feature folder and customize.
