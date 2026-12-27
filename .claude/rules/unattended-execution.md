# Unattended E2E Execution (arc template)

**Goal: long-running, hands-off sessions with minimal supervision**, across projects. UI projects
also follow [unattended-execution-ui.md](unattended-execution-ui.md).

Plan artifact, arc shape (phases A/B/C, owner sitting) and session setup live in
[unattended-execution-arc.md](unattended-execution-arc.md); it loads when a file under
`docs/plans/` is touched.

## Per-milestone discipline (after every major milestone / merged PR)

- **Git:** branch per topic; commits by topic (`feat`/`fix`/`test`/`docs`/`chore`); push +
  squash-merge ONLY when all CI + tests pass; delete stale remote AND local branches.
- **No operator commands in repo files:** never write a privileged or machine-specific command
  (branch-protection bypass flags, token-unsetting wrappers) into docs, plans, skills, CONTRIBUTING,
  examples or workflow comments; keep them in private memory, describe the step neutrally.
- **Docs & issues audit:** CHANGELOG, README, architecture/ADRs, roadmap, userstory, registries,
  contract doc (e.g. `docs/CONTRACT.md`). New URLs, env vars, CLI switches documented? Close shipped
  issues; advance, never auto-close, multi-item trackers. A CI test asserting the contract doc
  against live source is preferred and must still pass.
- **Progress report (concise):** shipped, next, overall % of plan, blocked/deferred (+ pre-staged).
  Every message that closes a task or milestone ends with a `Status:` block holding this report,
  unasked.
- A `/goal` stop condition names a state the approved path can reach (e.g. "open signed PR with
  green CI, or merged on the owner's OK, or dropped with a reason") and excludes owner-gated items.
  Every goal, loop or stop condition lists an owner pause as an exit; record the pause point in the
  plan's opening status before stopping.

## Quality gates (always)

- Strict TDD: model expected behavior first (RED); non-trivial tests only, for modules, not simple
  scripts/config; for rendering/wiring, e2e is the test.
- Run the EXACT CI gate locally before pushing (validate target incl. format checks, never à la
  carte) plus the dependency/security audit. Assume strict lint, typing, security.
- A monitor step fails on any exit code it doesn't expect: map known codes (0 = nothing new, 1 = new
  items with a non-empty report); fail on others, an empty expected report, or a skipped source.
  Skips surface as `::warning::` and in the step summary, never a quiet green run. From
  `qte77/ai-agents-research` `AGENT_LEARNINGS.md` (lines 31-34), ai-agents-research#837.
- **Owner questions:** before opening a question, complete every review and merge that is ready.
  A message that leaves an owner item waiting (a decision, approval or blocker) ends in the question
  dialog, after its `Status:` block if it has one: per item a short summary and what the owner is
  asked to decide or do, never a question written as prose. This holds for periodic check-ins
  (a `/loop` or recurring status prompt) too. Without a dialog tool, ask the same questions as one
  numbered list in a single message. Question format:
  [unattended-execution-arc.md](unattended-execution-arc.md) Phase B.
  No answer is never approval: after a timeout or dismissal the item stays open, whatever options or
  advice the result carries. Note it in the plan, do other work, ask again through the dialog when
  the owner next writes or at the next periodic check-in.
- **Disk:** before an install or new worktree, check free space where it writes; under 2 GB, don't
  start, report it, and delete nothing this session did not create.

## Context economy (see [context-management.md](context-management.md))

- Delegate discovery, audits and long ops to subagents; durable facts go in the plan or memory.
- Redirect verbose command output to files; read back only the relevant slice.
- **Scripts go in files:** write scripts, probe strings and multi-line edits to a file with the Write
  tool, then run the file. Never put heredocs, here-strings or multi-line inline code (`python3 -c`,
  `bash -c`) on the Bash command line; this overrides the harness hint to use heredocs. The command
  parser and guard hooks cannot judge such a line and prompt the owner, which stalls the run.
  Promoted from `AGENT_LEARNINGS.md`.
- **Wait, don't poll:** use completion notifications or a Monitor until-loop, no `sleep N; <cmd>`
  chains or hand re-reads. Background agents write results to a file; report them promptly.
- **Batch branch updates:** sweeping sibling PRs on a strict-status repo, merge serially, updating
  each branch just before its merge and checking its changed lines (ignoring hunk/index lines) still
  match the reviewed ones.
