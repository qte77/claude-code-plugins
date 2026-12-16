---
paths:
  - "docs/plans/**"
---

# Arc plans and session setup (unattended execution)

Part of [unattended-execution.md](unattended-execution.md). Loads when a file under `docs/plans/` is
read, written or edited; after a compaction it loads again only when that happens again.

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
    option first, what the agent does next for each answer, no private names. Without a dialog
    tool, ask the same questions as one numbered list in a single message.
  - Verify the summary's facts first (see `claim-verification.md`); an answer given on a wrong
    premise is not a decision.
- **Phase C, activation:** agent verifies, activates gated features, runs e2e, deploys.
- Each open agent-gated decision carries a recommended default; proceed with it, the owner
  overrides at the checkpoint. An owner gate never proceeds on a default.
- Ship data-dependent features dormant behind their gate; code never waits on data.
- List the arc's credentials/grants in the plan; the owner provisions them up front.
- Pre-approve capped, backup-first data writes (dry-run shown) rather than gating each one.

## Session setup (once per machine or headless run)

- **Enforce compaction:** the model cannot trigger `/compact`. Set
  `CLAUDE_CODE_AUTO_COMPACT_WINDOW=200000` (tokens, minimum 100000, capped at the model's window)
  and `BASH_MAX_OUTPUT_LENGTH` (e.g. 15000) in user-level settings `env`. Never also set
  `CLAUDE_AUTOCOMPACT_PCT_OVERRIDE`: it is a percentage of that window, so the pair compacts at about
  100K and thrashes. Removing a variable doesn't unset it in a running session; restart. See
  [env vars](https://code.claude.com/docs/en/env-vars).
- Headless runs: send `/compact [instructions]` as prompt input. A "what to preserve" section in
  CLAUDE.md shapes the summary (re-read from disk; path-scoped rules are not). Re-onboard with a
  `SessionStart` hook, matcher `compact` (stdout becomes context, 10,000-character cap): print a
  pointer to the plan Status and standing rules; workspace-setup and workspace-sandbox ship one
  ([hooks](https://code.claude.com/docs/en/hooks)). `PreCompact` may archive or block, and its
  stdout becomes instructions for the summary (10,000 characters); it cannot start a compaction.
- **Question timeout (optional):** user setting `askUserQuestionTimeout` (`60s`, `5m` or `10m`)
  closes an unanswered question. It does not run in background sessions, with Remote Control
  connected, or while the terminal window has focus.
