# Unattended E2E Execution (arc template)

**Goal: long-running, hands-off sessions with minimal supervision**, across projects. UI projects
also follow [unattended-execution-ui.md](unattended-execution-ui.md).

## Plan artifact (one per arc)

- ONE file per arc: `docs/plans/YYYY-MM-DD-NNNN-slug.md` (creation date, next free 4-digit number,
  never reused or renumbered). No separate handoff/onboarding files: merge them into the plan.
- The plan opens with status that onboards the next session (shipped, next in order, the loop,
  owner-gates, commands, watch-outs), then a code/file/source map (files, functions, line refs,
  external refs) so nobody re-maps, then approach.
- Sync plan + memory at every milestone. Close an arc by migrating the whole remainder to the next
  plan; never strand work.
- EXACTLY ONE remaining-work table: a row per open item with a **gate** (`agent`/`owner`/`data`) and
  a **done-when**. Other sections say HOW, never re-list WHAT is open.
- Strike the row in the SAME PR that ships it.
- No orphans: every item is shipped (PR number), deferred (gate + reason) or a live row. Audit at
  arc close.

## Arc shape

- **Phase A, agent-only:** front-load every agent-runnable slice; never interleave owner gates.
  Pre-stage each gate (unapplied migration SQL, remediation scripts, dry-run reports).
- **Phase B, ONE owner sitting:** batch all gates (migrations, DB mutations, spend).
  - Collect the owner's decisions through the question dialog, one question per item. Each
    question stands alone: a short summary of what is being decided and why, the recommended
    option first, what the agent does next for each answer, no private names. Check every fact
    in the summary at source before asking; an answer given on a wrong premise is not a decision.
- **Phase C, activation:** agent verifies, activates gated features, runs e2e, deploys.
- Each open decision carries a recommended default; proceed with it, the owner overrides at the
  checkpoint.
- Ship data-dependent features dormant behind their gate; code never waits on data.
- List the arc's credentials/grants in the plan; the owner provisions them up front.
- Pre-approve capped, backup-first data writes (dry-run shown) rather than gating each one.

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

## Context economy (see [context-management.md](context-management.md))

- Delegate discovery, audits and long ops to subagents; durable facts go in the plan or memory.
- **Enforce compaction:** the model cannot trigger `/compact`. Set
  `CLAUDE_CODE_AUTO_COMPACT_WINDOW=200000` (tokens, minimum 100000, capped at the model's window)
  and `BASH_MAX_OUTPUT_LENGTH` (e.g. 15000) in user-level settings `env`. Never also set
  `CLAUDE_AUTOCOMPACT_PCT_OVERRIDE`: it is a percentage of that window, so the pair compacts at about
  100K and thrashes. Removing a variable doesn't unset it in a running session; restart. See
  [env vars](https://code.claude.com/docs/en/env-vars).
- Headless runs: send `/compact [instructions]` as prompt input. A "what to preserve" section in
  CLAUDE.md shapes the summary (re-read from disk; path-scoped rules are not). Re-onboard with a
  `SessionStart` hook, matcher `compact` (stdout becomes context, 10,000-character cap): print a
  pointer to the plan Status and standing rules; workspace-setup and workspace-sandbox ship one ([hooks](https://code.claude.com/docs/en/hooks)).
  `PreCompact` may archive/block, never trigger or rewrite.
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
- **Preserve through compaction:** current arc + state · shipped list (PR numbers) · ordered next
  steps + done-whens · branch/PR/CI state + uncommitted work · parked owner gates + pre-staged
  artifacts · open decisions + defaults. Drop raw output and distilled search results.
