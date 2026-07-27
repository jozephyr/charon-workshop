# Fix: [Bug Title]

**Fix ID**: NNN  
**Status**: Investigating | In Progress | Fixed | Verified  
**Severity**: Critical | High | Medium | Low  
**Owner**: [Name]  
**Reported**: [Date]  
**Target Fix**: [Date/Version]

---

## Bug Description

[Clear description of the bug behavior. What is happening that shouldn't be?]

### Expected Behavior

[What should happen instead]

### Actual Behavior

[What is actually happening]

---

## Reproduction Steps

1. [Step 1]
2. [Step 2]
3. [Step 3]
4. Observe: [What you see that indicates the bug]

### Environment

- **Deployment**: [dev/staging/prod]
- **Browser/Client**: [if applicable]
- **User Role**: [[PRIVILEGED]/[STANDARD]/etc.]
- **Data Conditions**: [Specific data that triggers the bug]

### Frequency

- [ ] Always reproducible
- [ ] Intermittent (approximately X% of the time)
- [ ] Rare/specific conditions only

---

## Impact Assessment

### Affected Users

- [ ] All [PRIVILEGED]s
- [ ] Specific [PRIVILEGED]s (describe criteria)
- [ ] External API consumers
- [ ] Internal systems only

### Affected Functionality

| Area | Impact |
|------|--------|
| [Feature/Endpoint] | [Description of impact] |

### Business Impact

- **Customer Impact**: [How does this affect customers?]
- **Data Integrity**: [Any data corruption or loss?]
- **Security**: [Any security implications?]
- **Compliance**: [Any compliance violations?]

---

## Affected Stories/Requirements

Reference stories from `covenants/2-stories.md`:

| Story ID | Title | How Affected |
|----------|-------|--------------|
| US-X.X | [Story title] | [How this story is broken] |

### Related Requirements

| Requirement ID | Description | Status |
|----------------|-------------|--------|
| FR-X.X | [Requirement] | Broken/Degraded |

---

## Root Cause Summary

[After investigation, summarize the root cause here]

**Category**:
- [ ] Logic error
- [ ] Race condition
- [ ] Data validation gap
- [ ] Configuration issue
- [ ] External dependency
- [ ] Edge case not handled
- [ ] Other: ____________

**Code Location**: [File(s) and line(s) where the bug exists]

---

## Fix Approach

[Brief description of the chosen fix approach]

### Alternatives Considered

| Alternative | Pros | Cons | Why Not Chosen |
|-------------|------|------|----------------|
| [Alternative 1] | [Pros] | [Cons] | [Reason] |

---

## Regression Prevention

### Required Tests

| Test Type | Description | File |
|-----------|-------------|------|
| Unit | [Test description] | [test file path] |
| Integration | [Test description] | [test file path] |
| E2E | [Test description] | [e2e file path] |

### Test Cases

- [ ] Test case that reproduces the original bug
- [ ] Test case for edge case 1
- [ ] Test case for edge case 2

---

## API/Database Changes

### API Changes

- [ ] No API changes required
- [ ] API behavior change (document below)

| Method | Path | Change |
|--------|------|--------|
| [METHOD] | [/path] | [What changes] |

### Database Changes

- [ ] No database changes required
- [ ] Schema change required
- [ ] Data migration required

---

## Security Considerations

### Security Controls Affected

| Control ID | Impact | Verification |
|------------|--------|--------------|
| SEC-XXX-NNN | [Impact] | [How to verify] |

### Security Review Required

- [ ] No security review needed
- [ ] Security review required (reason: _________)

---

## Rollback Plan

If the fix causes issues:

1. [Rollback step 1]
2. [Rollback step 2]
3. [How to verify rollback succeeded]

---

## References

- Related tickets: [Link to issue tracker]
- Error logs: [Link to log entries]
- Customer reports: [Reference if applicable]
- Related fixes: [Link to similar past fixes]
