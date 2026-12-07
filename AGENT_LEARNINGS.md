---
title: Agent Learning Documentation
description: Non-obvious patterns that prevent repeated mistakes across sprints
---

## Template

- **Context**: When/where this applies
- **Problem**: What issue this solves
- **Solution**: Implementation approach
- **Example**: Working code
- **References**: Related files

## Learned Patterns

### Workflows pushing to a shared branch need `concurrency:`

- **Context**: GHA workflows that push to a long-lived shared branch (`gh-pages`, deployment, release) from multiple jobs or via repeated `workflow_dispatch`.
- **Problem**: Parallel runs each fetch the branch, do work, then push — second pusher hits non-fast-forward rejection. Wasted compute scales with run length (we lost 48 min of commit generation).
- **Solution**: Declare a workflow-level concurrency group keyed by the shared branch.
- **Example**:

  ```yaml
  concurrency:
    group: gh-pages-paint
    cancel-in-progress: false
  ```

- **References**: qte77/gha-contribution-ascii PR #77; failed run 23672476504.

### Plugins bundle a dynamic workflow as a `scriptPath`-referenced `.js` file

- **Context**: Shipping a parallel fan-out dynamic workflow inside a marketplace plugin so a skill can drive it (e.g. `auditing-readme` batch repo audit, `auditing-code-security` OWASP fan-out).
- **Problem**: `workflows/` is NOT a plugin component type (components are skills, agents, hooks, MCP, LSP, monitors, themes), so a plugin cannot register a `/<name>` workflow, and authoring one inline each run is non-deterministic.
- **Solution**: Ship the script as a plain bundled file; have the SKILL.md instruct Claude to call the Workflow tool by absolute path via `${CLAUDE_PLUGIN_ROOT}` (substituted in skill content). A skill whose instructions tell Claude to call Workflow is itself a documented opt-in, so it works with `ultracode` off. `args` reaches the script as a JSON string — parse defensively. Keep workflow agents read-only so the only permission to pre-grant is the Workflow tool itself.
- **Example**:

  ```js
  // SKILL.md gate: Workflow({ scriptPath: "${CLAUDE_PLUGIN_ROOT}/workflows/x.js", args })
  const a = typeof args === 'string' ? JSON.parse(args) : (args ?? {})
  ```

- **References**: `plugins/readme-generator/workflows/audit-repos.js` (#162), `plugins/security-audit/workflows/audit-owasp.js`; `.claude/rules/skill-authoring.md`.

### Lint every changed `.md` (CHANGELOG included) with markdownlint-cli2 before pushing

- **Context**: Docs/CHANGELOG edits in this repo; CI runs markdownlint via the `qte77/.github` reusable.
- **Problem**: Two PRs in arc 0001 failed CI on CHANGELOG entries (MD038 space inside a code span,
  MD034 bare URL) because only the "main" files were linted locally. A local run also floods MD013/MD060
  (CI's config differs), which hides the real hits.
- **Solution**: Lint all changed `.md` plus CHANGELOG; treat everything except MD013/MD060 as real.
- **Example**:

  ```bash
  npm exec --yes --package=markdownlint-cli2 -- markdownlint-cli2 $(git diff --name-only origin/main -- '*.md') CHANGELOG.md
  ```

- **References**: #198 (MD038), #228 (MD034); plan `docs/plans/2026-09-24-0001-hygiene-and-release.md`.

### Scripts and probes go in files, not on the Bash command line

- **Context**: Unattended agent sessions that run scripts, probes or multi-line edits through Bash.
- **Problem**: In the 2026-11/12 estate maintenance arc, Bash calls carrying heredocs, here-strings or
  multi-line inline code stalled on owner prompts. The permission parser could not judge them, and
  the dotfiles rm-guard hook asks when a heredoc or here-string body may run as a command. The arc's
  orchestrator counted the third occurrence on 2026-12-07.
- **Solution**: Write the script or probe to a file with the Write tool and run the file.
  Promoted to `.claude/rules/unattended-execution.md` (Context economy, "Scripts go in files").
- **Example**: write `probe.py` with Write, then run `python3 /abs/path/probe.py` instead of
  `python3 - <<'EOF' ... EOF`.
- **References**: owner decision 2026-12-07 (item 3); `.claude/rules/compound-learning.md` step 3.
