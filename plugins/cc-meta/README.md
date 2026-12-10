# cc-meta

Claude Code meta-skills for cross-project synthesis and session intelligence.

## Skills

- **synthesizing-cc-bigpicture** — Synthesizes a living meta-plan across Claude Code sessions, plans, tasks, and team communications. Surfaces reasoning modes (diverge/converge, inductive/deductive, top-down/bottom-up) per work stream and project-arching TODOs/DONEs.
- **distilling-plan-learnings** — Extracts decisions, rejected alternatives, and patterns from recent plans into a persistent learnings document. Use after completing a plan or sprint.
- **compacting-context** — Distills verbose outputs into structured summaries following ACE-FCA principles. Use after pollution sources (searches, logs, JSON) or at phase milestones.
- **summarizing-session-end** — Auto-generates a session summary on SessionEnd hook. Writes structured notes to `~/.claude/session-summaries/` for bigpicture synthesis.
- **handing-off-session** — Generates structured session handoff notes for cross-session continuity. Stateless markdown files in `.claude/handoffs/`.
- **persisting-bigpicture-learnings** — Persists bigpicture synthesis as dated snapshots in a learnings hub. Maintains latest pointer + append-only archive for cross-session compound learning.
- **mining-session-patterns** — Extracts actionable patterns from session JSONL files: error-fix sequences, tool failure rates, and cost signals for compound learning.
- **cross-checking-research** — Cross-checks a consumer repo against a research hub both ways: pulls hub concepts/sources to cite or adopt, pushes the repo's reusable findings back as ready-to-PR drafts. Drives the bundled `workflows/research-cross-check.js`.
- **go**, **done**, **wrap**, **salvage** — owner-only commands (`disable-model-invocation: true`, so Claude never starts them): proceed under the rules; close out a task with docs, issues, open items and a `Status:` block; wrap up the session; salvage and stop this session's background tasks.

## Usage

```bash
/summarizing-session-end  # Triggered automatically by SessionEnd hook
```

## SessionEnd Hook Configuration

Add to your `.claude/settings.json` to auto-trigger session summaries:

```json
{
  "hooks": {
    "SessionEnd": [
      {
        "type": "prompt",
        "prompt": "/summarizing-session-end"
      }
    ]
  }
}
```

## MEMORY.md seed (SessionStart hook)

Shipped in `hooks/hooks.json`. On session start, `hooks/scripts/setup-cc-meta.sh` copies the seed
template `examples/memory/MEMORY.md` to `MEMORY.md` in the session's working directory if none exists.
It does nothing inside a git work tree, so it never adds an untracked file to a repository (#155).
Retirement is tracked in #201.

## Handoff Reminder (Stop hook)

Shipped in `hooks/hooks.json`. When Claude stops and the git working tree has uncommitted changes,
it shows a one-line reminder to run `/handing-off-session` — at most once per session. It uses
`systemMessage` (shown to you, not sent to the model), so it costs no tokens and doesn't continue the
turn. Requires `jq` and `git`; otherwise it does nothing. Disable it in `.claude/settings.local.json`:

```json
{ "env": { "CC_META_HANDOFF_REMINDER": "0" } }
```

## BigPicture Usage

```bash
/synthesizing-cc-bigpicture                          # All projects, all time
/synthesizing-cc-bigpicture Agents-eval              # Single project
/synthesizing-cc-bigpicture Agents-eval 7d           # Single project, last 7 days
/synthesizing-cc-bigpicture all 30d ./bigpicture.md  # All projects, 30 days, custom output
```

## Install

```bash
claude plugin install cc-meta@qte77-claude-code-plugins
```
