---
name: compacting-context
description: Writes a structured checkpoint of the work so far for the plan. Use at a phase milestone or before a handover. Does not free context and is not `/compact`.
compatibility: Designed for Claude Code
argument-hint: "[compaction-name]"
metadata:
  intended-tools: Read, Grep, Glob
  context: fork
  agent: Explore
  model: sonnet
  stability: stable
  content-hash: sha256:a78dc80afd2db1595bf9e98f183a19d02f77039f9bc180ac8346386ac9c6f923
---

# Context Compaction (ACE-FCA)

Writes a structured checkpoint of the work so far, following ACE-FCA principles.

## When to Use

At a milestone or before a handover, to write the checkpoint that lets the plan survive a compaction
(see `references/context-management.md`). Not after each verbose output: running it adds to the context.

## Workflow

1. **Identify noise** - What raw output stays out of the checkpoint?
2. **Extract signal** - Correct + Complete info only
3. **Structure output** - Use template format below

## Output Template

```markdown
# Compaction: {{name}}

## Trajectory
<!-- Research status → Planning status → Implementation status -->

## Key Files
<!-- files touched with purpose -->

## Completed
<!-- done items -->

## Blockers
<!-- blocking issues (empty if none) -->

## Findings
<!-- key discoveries, distilled outputs from logs/JSON/tests -->
```

## Quality Check

- Correct > Complete > Minimal
- No raw dumps, only structured summaries
- Enough to continue, no more
- Update working plan with compaction output (don't orphan it)
