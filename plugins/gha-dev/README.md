# gha-dev

Skills for creating and publishing GitHub Actions to the Marketplace.

## Skills

| Skill | Trigger |
|-------|---------|
| `creating-gha` | Scaffolding a new action, writing BATS tests, preparing a Marketplace release |

## What It Provides

- **TDD workflow**: BATS infra tests first (RED), then implement to pass (GREEN)
- **Marketplace requirements**: `action.yaml` fields, branding, README format
- **Signed commit pattern**: blob→tree→commit→branch→PR→squash via `gh api`
- **Release flow**: `bump-my-version` + floating major tag (`v0`, `v1`, ...)

## Scripts

`scripts/check-mechanical-pr.py OWNER/REPO NUMBER` is the tier-1 check from the shared
`review-tiers` rule, for workflow pin bumps only. It prints PASS when all of these hold:

- The author is a trusted bot (Dependabot or github-actions).
- Only workflow files change (the root `CHANGELOG.md` and new or edited `changelog.d/*.md|rst`
  fragments may ride along, unread; a new fragment must be a regular file). The files in the diff equal
  the PR's file list, which must be under 100 files.
- In every change block, each removed `uses:` line pairs with an added line that differs only in SHA
  and tag comment (same indentation, action and path). The tag moves up within the same major version
  (same minor for 0.x), the SHA is that tag's commit, and no `permissions:` line changes.
- No rename, copy, mode change, binary, added or deleted file (a new changelog fragment excepted), no
  control or Unicode separator character in a changed line, and the diff is valid UTF-8.
- The merge state is clean, the check list is non-empty and all green, and the head did not move while
  it ran.

Residuals by design: a pin with the same tag and a new SHA passes (it looks like a moved tag; the check
proves the SHA matches the tag today, not that the tag is trustworthy), and without required checks on
the base branch a slow workflow may not have registered its check yet. Lock-file and manifest bumps are not checked;
they are tier 2. Anything else prints FAIL with reasons. It needs `gh`; stdlib only.

`scripts/merge-pinned.py OWNER/REPO NUMBER:REVIEWED_SHA [...]` is the serial merge lane that follows a
review: each PR is squash-merged pinned to the head the reviewer approved, and the lane stops at the first
refusal. Per PR:

- The PR is open, not a draft, its head is the reviewed SHA, the author is Dependabot, github-actions or a
  login given with `--trust`, and no closing keyword (`#N` or an issue URL, negated or not) is in its title,
  body or commits.
- Expected checks are the base branch's required contexts (rulesets and classic protection, matched by
  name and app id), the checks seen on the reviewed head, and any `--require-check NAME[/APP_ID]`. With none
  at all it stops, so an empty set never passes.
- On a strict branch that is behind, it updates the branch once (pinned to the reviewed head). It accepts
  the next head only if it has exactly two parents, the reviewed head and a commit already in the base; any
  other head move stops it, and so does a PR retargeted to another base branch. A PR that could never merge (no checks expected, a truncated check list) stops
  before any update.
- It merges only when every expected check is complete, no GitHub Actions check suite is still queued
  without a check-run, every check-run and status is green, each required context is a success, and the
  diff matches the reviewed one. The merge state then only has to be clean or unstable.
- The diff match is per file and in order: file headers, mode, rename and binary lines and every added or
  removed line. Hunk positions, context and index lines are ignored, since a branch update shifts them.
  Both diffs are read at their pinned commits (the reviewed head, then the head being merged) from the
  compare API, as bytes split only on line feeds, so a carriage return stays part of its line. A line
  inside a change block that does not start with a space, `+`, `-` or `\` stops it, as does a malformed
  `index` line.
- A check suite that completed with no check-run and is not green (a workflow run that failed before any
  job started) stops it, because no check-run shows that failure. On bot-opened PRs every `pull_request`
  workflow can end this way while only CodeFactor reports, which GitHub shows as unstable;
  `--allow-jobless-failures` prints those suites as WARN and merges. A queued suite with no check-run from
  another app (an installed app with nothing to run) only prints WARN.

Residuals by design: after its own update, a workflow on the new head whose name was not on the reviewed
head and has not created its check suite yet is not waited for. Because context is ignored, an added line
moved elsewhere in the same file, with the same order of changed lines and hunks, still matches. `--dry-run` reads and decides but never updates or merges; `--timeout` sets the minutes to
wait for checks (default 30). It uses `gh` with whatever credentials it has; stdlib only.

## Settings

Grants Bash permissions for: `gh`, `bats`, `shellcheck`, `actionlint`.

## Install

```bash
claude plugin install gha-dev@qte77-claude-code-plugins
```
