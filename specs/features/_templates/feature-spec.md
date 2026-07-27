# Feature: [Feature Name]

**Feature ID**: NNN  
**Status**: Draft | In Progress | Complete  
**Owner**: [Name]  
**Created**: [Date]  
**Target Release**: [Version/Date]

---

## Overview

[Brief description of the feature and its purpose. 2-3 sentences.]

### Goals

- [Goal 1]
- [Goal 2]
- [Goal 3]

### Non-Goals

- [What this feature explicitly does NOT do]

---

## User Stories

Reference stories from `covenants/2-stories.md`:

| Story ID | Title | Priority | Status |
|----------|-------|----------|--------|
| US-X.X | [Story title] | Must Have | Pending |
| US-X.X | [Story title] | Should Have | Pending |

### New Stories (if any)

If this feature requires new stories not in `covenants/2-stories.md`:

#### US-X.X: [New Story Title]

**As a** [role]  
**I want to** [action]  
**So that** [benefit]

**Acceptance Criteria:**
- [ ] [Criterion 1]
- [ ] [Criterion 2]
- [ ] [Criterion 3]

---

## Requirements Traceability

| Requirement ID | Description | Priority | Status |
|----------------|-------------|----------|--------|
| FR-X.X | [Requirement] | Must Have | Pending |
| NFR-X.X | [Requirement] | Must Have | Pending |

---

## Security Considerations

### Security Controls

| Control ID | Description | Implementation | Status |
|------------|-------------|----------------|--------|
| SEC-XXX-NNN | [Control] | [How implemented] | Pending |

### Threat Considerations

| Threat | Risk | Mitigation |
|--------|------|------------|
| [Threat description] | Medium | [Mitigation approach] |

### Compliance Impact

- [ ] Requires update to `covenants/11-security.md`
- [ ] Requires update to `covenants/12-compliance.md`
- [ ] No compliance impact

---

## API Changes

### New Endpoints

| Method | Path | Description |
|--------|------|-------------|
| POST | /path | [Description] |
| GET | /path/{id} | [Description] |

### Modified Endpoints

| Method | Path | Change |
|--------|------|--------|
| GET | /existing | [What changes] |

**Note**: Update `covenants/7-api.md` before implementation.

---

## Database Changes

### New Tables

| Table | Purpose |
|-------|---------|
| `table_name` | [Purpose] |

### Modified Tables

| Table | Change |
|-------|--------|
| `existing_table` | Add column `new_column` |

### Migrations Required

- [ ] Schema migration script needed
- [ ] Data migration script needed
- [ ] No migration needed

**Note**: Update `covenants/8-storage.md` before implementation.

---

## UI Changes

### New Pages

| Page | Route | Description |
|------|-------|-------------|
| [Page Name] | /route | [Description] |

### Modified Pages

| Page | Change |
|------|--------|
| [Page Name] | [What changes] |

### Components

- [ ] New components required: [list]
- [ ] Modified components: [list]
- [ ] No UI changes

---

## Dependencies

### External Dependencies

- [Library/service and version]

### Internal Dependencies

- [Other features that must be complete first]

### Blocked By

- [Issues or features blocking this work]

---

## Risks

| Risk | Likelihood | Impact | Mitigation |
|------|------------|--------|------------|
| [Risk description] | Medium | High | [Mitigation plan] |

---

## Open Questions

1. [Question needing resolution]
2. [Question needing resolution]

---

## References

- Related specs: [List spec files]
- External docs: [Links]
- Design mockups: [Figma links]
