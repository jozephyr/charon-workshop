# Tasks: [Feature Name]

**Feature ID**: NNN  
**Created**: [Date]  
**Status**: Not Started | In Progress | Complete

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

### User Story: US-X.X — [Story Title]

| # | Task | File(s) | Deps | Parallel | Status |
|---|------|---------|------|----------|--------|
| 1 | Update API covenant | `covenants/7-api.md` | - | [P] | · |
| 2 | Update storage covenant | `covenants/8-storage.md` | - | [P] | · |
| 3 | Create migration script | `database/migrations/` | 2 | | · |
| 4 | Run migration on dev | - | 3 | | · |
| 5 | Create handler/controller | `[path/to/handlers]/[action]` | 4 | | · |
| 6 | Update routing config | `[routing_config]` | 5 | | · |
| 7 | Deploy backend | - | 6 | | · |
| 8 | Add API client method | `src/api/[feature].api.ts` | 7 | | · |
| 9 | Create UI component | `src/components/[feature]/` | 8 | | · |
| 10 | Create/update page | `src/pages/[Feature].tsx` | 9 | | · |
| 11 | Build and deploy frontend | - | 10 | | · |
| 12 | Add integration test | `tests/api/test_[feature].py` | 7 | | · |
| 13 | Add E2E test | `[e2e_dir]/e2e/` | 11 | | · |

#### Checkpoint: US-X.X Complete

- [ ] API endpoint working
- [ ] UI functional
- [ ] Tests passing
- [ ] Audit logging verified

---

### User Story: US-X.Y — [Story Title]

| # | Task | File(s) | Deps | Parallel | Status |
|---|------|---------|------|----------|--------|
| 14 | [Task description] | `[file]` | 7 | [P] | · |
| 15 | [Task description] | `[file]` | 14 | | · |

#### Checkpoint: US-X.Y Complete

- [ ] [Validation criterion]
- [ ] [Validation criterion]

---

### Security Tasks

| # | Task | Control | File(s) | Deps | Status |
|---|------|---------|---------|------|--------|
| S1 | Add audit logging | SEC-AUDIT-002 | Handler files | 5 | · |
| S2 | Add security test | SEC-XXX | `tests/api/test_security_*.py` | 7 | · |
| S3 | Update security covenant | - | `covenants/11-security.md` | S1 | · |
| S4 | Update compliance covenant | - | `covenants/12-compliance.md` | S3 | · |

---

### Documentation Tasks

| # | Task | File(s) | Deps | Status |
|---|------|---------|------|--------|
| D1 | Update as-built covenant | `covenants/9-as-built.md` | All | · |
| D2 | Update test covenant | `covenants/10-test.md` | 12, 13 | · |
| D3 | Update README (if needed) | `README.md` | All | · |

---

## Progress Summary

| Category | Total | Complete | Remaining |
|----------|-------|----------|-----------|
| Implementation | X | 0 | X |
| Security | X | 0 | X |
| Documentation | X | 0 | X |
| **Total** | **X** | **0** | **X** |

---

## Blockers

| Blocker | Impact | Owner | Resolution Date |
|---------|--------|-------|-----------------|
| [None currently] | - | - | - |

---

## Notes

### Parallel Execution Guide

Tasks marked `[P]` can run simultaneously:
- Tasks 1 and 2 can run in parallel (spec updates)
- After checkpoint, some frontend and test tasks can parallelize

### Dependency Chain

```
Specs (1,2) → Migration (3,4) → Backend (5,6,7) → Frontend (8,9,10,11)
                                      ↓
                               Tests (12,13)
```

---

## Daily Progress Log

### [Date]

- Started: [tasks]
- Completed: [tasks]
- Blocked: [tasks]
- Notes: [any notes]
