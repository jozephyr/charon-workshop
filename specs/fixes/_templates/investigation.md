# Investigation: [Bug Title]

**Fix ID**: NNN  
**Investigator**: [Name]  
**Date Started**: [Date]  
**Status**: In Progress | Complete

---

## Purpose

[What are we trying to understand? What decisions will this investigation inform?]

---

## Symptoms

### Observed Behavior

1. [Symptom 1 - what was observed]
2. [Symptom 2 - what was observed]
3. [Symptom 3 - what was observed]

### Error Messages

```
[Paste relevant error messages, stack traces, or log entries]
```

### Timing/Frequency

- First observed: [Date/time]
- Frequency: [Always/Intermittent/Rare]
- Pattern: [Any patterns in when it occurs]

---

## Reproduction Analysis

### Successful Reproduction

- [ ] Bug successfully reproduced
- [ ] Unable to reproduce (see notes below)

### Minimal Reproduction Steps

1. [Minimal step 1]
2. [Minimal step 2]
3. [Result]

### Conditions Required

| Condition | Value | Required? |
|-----------|-------|-----------|
| [Data state] | [Value] | Yes/No |
| [Timing] | [Value] | Yes/No |
| [User state] | [Value] | Yes/No |

### Reproduction Script (if applicable)

```[language]
# Script or commands to reproduce the bug
```

---

## Code Analysis

### Entry Point

**File**: `[path/to/file]`  
**Function**: `[function_name]`  
**Line**: [line number]

```[language]
# Relevant code snippet showing the entry point
```

### Execution Path

```
[function1] 
  → [function2]
    → [function3] ← Bug occurs here
      → [expected: X, actual: Y]
```

### Problematic Code

**File**: `[path/to/file]`  
**Lines**: [start-end]

```[language]
# The code that contains the bug
# Add comments explaining why this is wrong
```

### Related Code Paths

| File | Function | Relationship |
|------|----------|--------------|
| [file] | [function] | [How it's related] |

---

## Root Cause Analysis

### 5 Whys

1. **Why** did [symptom occur]?
   - Because [reason 1]
2. **Why** [reason 1]?
   - Because [reason 2]
3. **Why** [reason 2]?
   - Because [reason 3]
4. **Why** [reason 3]?
   - Because [reason 4]
5. **Why** [reason 4]?
   - Because [ROOT CAUSE]

### Root Cause Statement

[Clear, concise statement of the root cause]

**Category**:
- [ ] Logic error — incorrect algorithm or condition
- [ ] Race condition — timing-dependent failure
- [ ] Missing validation — input not properly checked
- [ ] State management — incorrect state transitions
- [ ] Data corruption — bad data in database
- [ ] Configuration — misconfigured setting
- [ ] External dependency — third-party service issue
- [ ] Edge case — unhandled scenario
- [ ] Other: ____________

---

## Impact Analysis

### Direct Impact

| Component | Impact |
|-----------|--------|
| [Component 1] | [How affected] |
| [Component 2] | [How affected] |

### Indirect Impact

Are there other areas that might be affected by the same root cause?

| Area | Potentially Affected? | Notes |
|------|----------------------|-------|
| [Related feature] | Yes/No/Investigate | [Notes] |

### Data Impact

- [ ] No data corruption
- [ ] Data may be corrupted (scope: _________)
- [ ] Data cleanup required

---

## Evidence

### Log Entries

```
[Relevant log entries with timestamps]
```

### Database State

```sql
-- Query that shows the problematic state
SELECT * FROM [table] WHERE [condition];

-- Results:
-- [Summarize relevant findings]
```

### Screenshots/Recordings

- [Link or description]

---

## Hypothesis Testing

### Hypothesis 1: [Theory]

**Test**: [How to verify]  
**Result**: Confirmed/Rejected  
**Notes**: [Observations]

### Hypothesis 2: [Theory]

**Test**: [How to verify]  
**Result**: Confirmed/Rejected  
**Notes**: [Observations]

---

## Fix Recommendations

### Recommended Fix

[Describe the recommended fix approach]

**Rationale**: [Why this approach]

**Code Changes**:

| File | Change |
|------|--------|
| [file] | [What to change] |

### Quick Fix (if different from proper fix)

[If there's a quick workaround vs. proper fix]

**Trade-offs**: [What we sacrifice for speed]

### Alternatives Considered

| Alternative | Pros | Cons |
|-------------|------|------|
| [Alt 1] | [Pros] | [Cons] |
| [Alt 2] | [Pros] | [Cons] |

---

## Prevention

### How Could This Have Been Prevented?

- [ ] Better input validation
- [ ] More comprehensive tests
- [ ] Code review missed it
- [ ] Spec gap
- [ ] Other: ____________

### Recommendations for Future

1. [Recommendation 1]
2. [Recommendation 2]

---

## Action Items

- [ ] Create regression test
- [ ] Implement fix
- [ ] Update spec (if needed): [which spec]
- [ ] Check for similar issues in: [related areas]
- [ ] Data cleanup (if needed): [scope]

---

## References

- Related code: [Links to relevant files]
- Documentation: [Links]
- Similar past issues: [References]
