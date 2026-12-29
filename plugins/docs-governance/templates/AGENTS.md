# Agent Instructions

**Behavioral rules, compliance requirements, and decision frameworks for AI
coding agents.** For technical workflows and coding standards, see
[CONTRIBUTING.md](CONTRIBUTING.md). For project overview, see
[README.md](README.md).

**External References:**

- @CONTRIBUTING.md — Command reference, testing guidelines, code style patterns
- @AGENT_LEARNINGS.md — Pattern discovery and knowledge sharing

## Claude Code Infrastructure

**Rules** (`.claude/rules/`): Session-loaded constraints (always active)
**Skills** (`.claude/skills/`): Modular capabilities with progressive disclosure

## Core Rules & AI Behavior

<!-- Project-specific rules. Common starting points:
- Follow SDLC principles: maintainability, modularity, reusability, adaptability
- Never assume missing context — ask if uncertain
- Never hallucinate libraries — only use packages verified in dependencies
- Always confirm file paths exist before referencing
- Never delete existing code unless explicitly instructed
- Document new patterns in AGENT_LEARNINGS.md
- Request human feedback as described in Escalation
-->

## Task Tracking Authority

<!-- Define your task tracking hierarchy. Example chain:
GitHub Issues → per-repo TODO.md → cross-project state → session plans
-->

## Decision Framework

**Priority Order:** User instructions > AGENTS.md compliance > Documentation
hierarchy > Project patterns > General best practices

**When to Escalate** (see [Escalation](#escalation) for how):

- User instructions conflict with safety/security practices
- AGENTS.md rules contradict each other
- Required information completely missing
- Actions would significantly change project architecture
- Critical dependencies unavailable

## Escalation

GitHub Issues are the source of truth for anything that outlives the session.
How a run escalates depends on whether someone is there to answer:

| Run type | How it escalates |
| --- | --- |
| Interactive | Ask the owner in the session. If it outlives the session, open a GitHub Issue; verify its claims and leave out private details |
| Non-interactive with a runner (Actions) | Write a short blocked note and exit. A runner step, not the agent, opens or updates one issue per blocker (label `agent-blocked`) |
| Non-interactive without a runner (local `claude -p`, cloud) | Say so in the final output and exit non-zero. Plan-driven runs also add an owner-gate row to the plan |

A non-interactive agent never opens issues itself: it reads untrusted input,
so a model holding an issue-write token can be steered into posting. Prefer a
safe default and park the decision for the owner; a blocker is the exception.
A workflow that has no such runner step follows the last row.

## Compliance Requirements

<!-- Project-specific quality gates. Common ones:
1. Command Execution: use project make recipes or standard tooling
2. Quality Validation: run validation before task completion
3. Coding Style: follow existing project patterns
4. Documentation Updates: update docs when introducing patterns
5. Testing: create tests for new functionality
-->

## Quality Thresholds

**Before starting any task, ensure:**

- **Context**: 8/10 — Understand requirements, codebase, dependencies
- **Clarity**: 7/10 — Clear implementation path
- **Alignment**: 8/10 — Follows project patterns
- **Success**: 7/10 — Confident in completing correctly

Below threshold: gather more context or escalate (see [Escalation](#escalation)).

## Agent Quick Reference

**Pre-task:** Read AGENTS.md → CONTRIBUTING.md, verify thresholds
**During:** Use project commands, follow patterns, document new ones
**Post-task:** Run validation, update CHANGELOG.md, document learnings,
escalate blockers
