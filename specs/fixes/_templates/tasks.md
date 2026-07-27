# Tasks: [Bug Title]

**Fix ID**: NNN  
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

### Investigation

| # | Task | File(s) | Deps | Status |
|---|------|---------|------|--------|
| 1 | Reproduce the bug | - | - | · |
| 2 | Identify root cause | - | 1 | · |
| 3 | Document investigation | `investigation.md` | 2 | · |
| 4 | Update fix spec with root cause | `spec.md` | 2 | · |

#### Checkpoint: Investigation Complete

- [ ] Bug reproducible
- [ ] Root cause identified and documented
- [ ] Fix approach decided

---

### Regression Test

| # | Task | File(s) | Deps | Status |
|---|------|---------|------|--------|
| 5 | Write regression test | `tests/api/test_*.py` | 4 | · |
| 6 | Verify test fails | - | 5 | · |

#### Checkpoint: Test Ready

- [ ] Test accurately reproduces the bug
- [ ] Test fails with current code
- [ ] Edge cases covered

---

### Implementation

| # | Task | File(s) | Deps | Status |
|---|------|---------|------|--------|
| 7 | Implement fix | [affected files] | 6 | · |
| 8 | Verify regression test passes | - | 7 | · |
| 9 | Run full test suite | - | 8 | · |
| 10 | Manual verification | - | 9 | · |

#### Checkpoint: Fix Verified

- [ ] Regression test passes
- [ ] All other tests pass
- [ ] Manual testing successful

---

### Documentation

| # | Task | File(s) | Deps | Parallel | Status |
|---|------|---------|------|----------|--------|
| 11 | Update as-built covenant (if needed) | `covenants/9-as-built.md` | 10 | [P] | · |
| 12 | Update test covenant | `covenants/10-test.md` | 10 | [P] | · |
| 13 | Add code comments (if needed) | [affected files] | 10 | [P] | · |

---

### Cleanup

| # | Task | File(s) | Deps | Status |
|---|------|---------|------|--------|
| 14 | Code review | - | 11,12,13 | · |
| 15 | Address review feedback | - | 14 | · |
| 16 | Merge to main | - | 15 | · |
| 17 | Archive fix folder | `fixes/NNN-*/` | 16 | · |

---

## Progress Summary

| Category | Total | Complete | Remaining |
|----------|-------|----------|-----------|
| Investigation | 4 | 0 | 4 |
| Testing | 2 | 0 | 2 |
| Implementation | 4 | 0 | 4 |
| Documentation | 3 | 0 | 3 |
| Cleanup | 4 | 0 | 4 |
| **Total** | **17** | **0** | **17** |

---

## Blockers

| Blocker | Impact | Owner | Resolution Date |
|---------|--------|-------|-----------------|
| [None currently] | - | - | - |

---

## Dependency Chain

```
Investigation (1-4) → Test (5-6) → Fix (7-10) → Docs (11-13) → Cleanup (14-17)
```

---

## Notes

### Key Files Affected

| File | Change Type |
|------|-------------|
| [file path] | [Add/Modify/Delete] |

### Related Components

- [Component 1]
- [Component 2]

---

## Daily Progress Log

### [Date]

- Started: [tasks]
- Completed: [tasks]
- Blocked: [tasks]
- Notes: [any notes]
