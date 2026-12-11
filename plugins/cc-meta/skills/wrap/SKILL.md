---
name: wrap
description: Wrap up the session - park work, sync plan status and memory, stop own background tasks, print a compact message and a title for the next session. Owner-only.
compatibility: Designed for Claude Code
disable-model-invocation: true
metadata:
  intended-tools: Read, Write, Edit, Bash
  context: inline
  stability: development
---

# Wrap

Wrap up this session.

1. Finish or park the current step. Name any uncommitted work; never leave it unmentioned.
2. Update the plan's opening Status (shipped, next in order, owner gates, pause point) and save
   durable facts to memory.
3. For each subagent or background task this session started: read its result (never a full
   transcript), save durable findings to the plan or memory, then stop it by its id.
4. Print two things for the next session:
   - a `/compact` instruction listing what to preserve: arc and state, shipped PRs, ordered next
     steps with done-whens, branch/PR/CI state, uncommitted work, parked owner gates and
     pre-staged artifacts, open decisions with defaults;
   - a short session title.
