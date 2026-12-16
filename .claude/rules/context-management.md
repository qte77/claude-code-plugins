# Context Management (ACE-FCA)

Principles for optimal context window utilization.

## Context Quality Equation

Quality output = Correct context + Complete context + Minimal noise

## Degradation Hierarchy (worst to best)

1. **Incorrect information** - worst, causes cascading errors (garbage in, garbage out)
2. **Missing information** - leads to assumptions (agent guesses, sometimes wrong)
3. **Excessive noise** - dilutes signal, wastes capacity (truth buried but still there)

Better to have less correct info than more info with errors.

## Compaction

- **You can't compact or restart.** Claude Code compacts on its own, at its auto-compact window or
  when idle; the owner can type `/compact`.
- **Expect it any time.** At each milestone and before any question or wait, save to the plan or
  memory: owner decisions word for word, open steps, full commit ids, running and uncommitted work,
  parked owner gates.
- **After one,** reread the plan status and check live state before acting or reporting.
- **Ask the owner for a fresh session** (plan updated first) at arc close, if you still contradict
  the plan after rereading it, or if a mistake or lost decision returns after a compaction.

## Subagent Usage

Use `researching-codebase` skill to:

- Isolate discovery artifacts from main context
- Return structured findings only
- Prevent search noise pollution

## Output Guidelines

- Prefer structured summaries over raw dumps
- Extract only relevant portions from large files
- Use targeted searches, not broad sweeps
