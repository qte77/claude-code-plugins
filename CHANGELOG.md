<!-- markdownlint-disable MD024 no-duplicate-heading -->

# Changelog

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

**Types of changes**: `Added`, `Changed`, `Deprecated`, `Removed`, `Fixed`, `Security`

## [Unreleased]

### Added

- `.github/workflows/check-marketplace-name.yaml`: CI fails when `.claude-plugin/marketplace.json`'s
  `name` is not `qte77-claude-code-plugins`, or when a file other than `CHANGELOG.md` refers to a
  plugin as `@qte77-claude-code-...` or `@qte77/claude-code-...` with any other name. A consumer's
  `enabledPlugins` entry under another name installs nothing on a fresh machine
- `.github/workflows/contact-data.yaml`: CI fails when a new commit holds an email address or
  phone number, in its author, message or added lines. Skipped:
  `plugins/commit-helper/hooks/scripts/mail-guard-test.py`,
  `plugins/docs-generator/scripts/writeup/citation-styles/`
- **commit-helper** 1.3.0: a hook that denies `git commit`, `git push` and `gh` calls carrying an email
  address that is not a noreply one. With a normal address as git `user.email`, Claude can't commit until you
  set a noreply address or `MAIL_GUARD=off`.
- **workspace-setup** 1.13.0, **workspace-sandbox** 1.11.0: shared rule `agentic-ci`. CI jobs that run an
  agent are allowed with fixed controls (two jobs, a spend-limited key in a protected environment, pinned
  tools, tier 3 review), and sessions leave an agent-written PR alone until an AI tier 3 review has approved
  its current head and the owner has agreed.
- **Test for `compact-reminder.sh`**: `.claude/scripts/compact-reminder-test.sh` compares the whole
  output of the hook: which plan it names, that no other file name gets in, and that it always exits 0. It
  runs in CI.

### Changed

- **docs-governance** 1.6.7, **workspace-setup** 1.15.2, **workspace-sandbox** 1.13.2: the README template
  is synced again with the qte77 canon, which added a Dependabot badge line for repos whose
  `.github/dependabot.yml` configures version updates. `make check_sync` passes again.
- **workspace-setup** 1.15.1, **workspace-sandbox** 1.13.1: shared rule `unattended-execution`, "Owner
  questions". A message that leaves an owner item waiting ends in the question dialog, after its `Status:`
  block, never in a question written as prose, periodic check-ins included; without a dialog tool, one
  numbered list. A timed-out question is asked again through the dialog.
- **python-dev** 2.1.11: the scaffolded `.github/dependabot.yaml` opens one grouped PR a month for Python
  packages instead of single PRs every week, and now covers GitHub Actions the same way. A repo that already
  has the file keeps it.
- **cc-meta** 1.21.0: the handoff reminder names `/cc-meta:wrap` instead of `/handing-off-session`. `wrap` uses
  the steps of `salvage` instead of repeating them. The README and the descriptions of `go`, `done`, `wrap`
  and `salvage` no longer say "owner-only": the setting stops Claude from starting them on its own, it does
  not limit who can.
- **Rules for hands-off runs** (workspace-setup 1.15.0, workspace-sandbox 1.13.0):
  - `context-management` no longer tells the model to keep the context at 40-60% and to compact. Claude Code
    compacts on its own, so the rule says what to save before that can happen, what to check afterwards, and
    when to ask the owner for a fresh session.
  - `unattended-execution`: finish the reviews and merges that are ready before asking the owner; no answer is
    never approval; no install or new worktree with less than 2 GB free. The separate list of what to preserve
    through a compaction is gone, `context-management` has it now.
  - `unattended-execution-arc`: only agent-gated decisions proceed on their default. The setup section covers
    `askUserQuestionTimeout` and says that the output of a `PreCompact` hook becomes instructions for the
    summary.
- **`compacting-context`** (cc-meta 1.21.1): described as what it does, writing a checkpoint for the plan. It
  does not free context. codebase-tools 1.4.9 and gha-dev 1.3.2 follow that wording.
- `AGENTS.md` is the only agent instruction file: the `CLAUDE.md` link to it is removed. Claude Code
  loads `AGENTS.md` by itself from 2.1.277 on, and from 2.1.281 on in sessions with telemetry off
- **settings templates, `git push` ask** (workspace-setup 1.14.0, workspace-sandbox 1.12.0): the blanket
  `Bash(git push:*)` ask is replaced by asks for the risky forms only: no refspec or `HEAD` (the current
  branch, also with options after `HEAD` or after `origin`), `main` or `master` by name, `:main`,
  `refs/heads/main`, force (`--force*`, `-f`, `-uf`), a `+` refspec, `--delete`, `-d`, `--prune`,
  `--mirror`, `--all`, any quoted, `$` or backtick operand, and `git -C`, `git -c`, `--git-dir`,
  `--work-tree` before `push`. A push that names a feature branch (`git push -u origin feat/x`) no longer
  matches an ask rule, so the permission mode decides; with sandbox auto-allow it runs without a prompt.
  The asks are a denylist with known gaps, not a guard. The guard is a server-side ruleset on the default
  branch, which a new or forked repo does not have until its owner adds one.
  `.claude/scripts/push-ask-test.py` checks the rules against a model of the matcher in CI. The setup hooks
  merge only `allow`, so an existing `.claude/settings.json` keeps its old ask; only fresh deploys get the
  change.
- **PR gate CLI pin**: `make validate` in CI now runs Claude Code 2.1.347 (was 2.1.312), installed with `npm ci`
  from the new lockfile in `.github/claude-code/`. Dependabot did not read the old pin, a version in the
  workflow's `env`; it checks the lockfile weekly and opens the bump PR
  for releases at least 7 days old. The install skips npm's install scripts and runs the CLI's own one by
  name, because npm 12 blocks them by default, and the job's checkout no longer keeps the token.
- **`make validate` is strict**: plugin warnings now fail it, for example a hook command with an unquoted
  `${CLAUDE_PLUGIN_ROOT}`. It also checks the content hashes of stable skills, which only CI did before.
- **README compatibility line**: points to the pinned Claude Code version instead of repeating it, so a
  Dependabot bump does not leave it stale.

### Removed

- **workspace-setup** 1.16.0, **workspace-sandbox** 1.14.0, **docs-governance** 1.7.0: `AGENT_REQUESTS.md` is no
  longer deployed or shipped as a template. The `AGENTS.md` templates have an `Escalation` section instead: ask in
  session, and use a GitHub Issue for what outlives it. Non-interactive agents never open issues themselves.
  `maintaining-agents-md` no longer reads the file. Copies already in a project, and its `AGENTS.md`, are not
  changed: move open requests to issues and update both by hand. This repo's own `AGENT_REQUESTS.md` is removed.
- **cc-meta** 1.21.0: the SessionStart hook that copied a `MEMORY.md` template into the working directory
  outside git work trees, with its script and template. Claude Code keeps its own memory per
  project in another place. A `MEMORY.md` that the hook left behind can be deleted if nothing was added to it.

### Fixed

- **workspace-setup** 1.16.1, **workspace-sandbox** 1.14.1: the status line handles a `context_window_size` of
  0 or less next to `current_usage`. Before, jq stopped with "divisor is zero" and every field read from the JSON came
  out empty; now the used share counts against the 200K default, as for a missing size.
- **python-dev** 2.1.14: the README says that a repo with its own Dependabot config, under either
  `.github/dependabot.yaml` or `.github/dependabot.yml`, keeps the workflow pins current only if that config
  has a `github-actions` entry. The pin check in `.claude/scripts/setup-python-dev-test.sh` also finds actions
  written as a quoted `"uses":` key or as a flow-style `- { uses: ... }` step, so a tag pin in either form
  fails it.
- **docs-generator** 1.0.13: the Makefile finds its plugin folder when make gets it as a relative path that
  starts with a dash, such as `make -f -plug/Makefile writeup`. Before, `dirname` stopped with "invalid option",
  the project folder was taken as the plugin folder, and `writeup` ran the project's own
  `scripts/writeup/run-pandoc.sh` if it had one.
- **python-dev** 2.1.13: the four scaffolded workflows pin their actions to commit SHAs (checkout v7.0.1,
  setup-uv v10.4.2) instead of the tags `v4` and `v5`. GitHub refuses to run workflows with tags in a repo
  that requires SHAs. Dependabot is set up to update these pins in this repo as well. Files that were deployed
  earlier stay as they are.
- **python-dev** 2.1.12: the scaffolded Dependabot config names `uv` instead of `pip`, because the scaffolded
  workflows install with `uv sync`. The setup hook no longer adds `.github/dependabot.yaml` to a repo that has a
  `.github/dependabot.yml`. Files that were deployed earlier stay as they are. New test
  `.claude/scripts/setup-python-dev-test.sh`, run in CI.
- **Hook commands with a space in the plugin path**: the hooks of nine more plugins quote
  `${CLAUDE_PLUGIN_ROOT}`. Before, none of them ran when the path contained a space. Patch bumps: cc-meta 1.20.1,
  docs-generator 1.0.8, embedded-dev 1.2.8, gha-dev 1.3.1, go-dev 1.0.6, market-research 1.0.6,
  python-dev 2.1.10, rust-dev 1.1.2, typescript-dev 1.1.4.
- **docs-generator** 1.0.9: the PDF commands in the skill work as written. Before, the plugin path was not filled
  in, `$$dir` became a process id, the setup help command would have started the installer (it is `HELP=1` now),
  a space in the plugin path broke the Makefile, and `make writeup` reported
  success without building a PDF. `make writeup` also skips optional chapters that do not exist.
- **docs-generator** 1.0.10: the Makefile and the printed setup command work from a plugin folder with an
  apostrophe, a double quote, `$` or a backtick in its path; before, they failed or the shell ran part of the
  path. `make writeup` finds the chapters in a `WRITEUP_DIR` with a space, and it stops when the project's
  `plantuml_render` target fails or does not exist (`SKIP_PUML=1` skips the diagrams); before, it built the
  PDF with old or missing diagrams. `make writeup_generate` passes the topic to the skill again. The new tests
  run in CI.
- **docs-generator** 1.0.11: chapter names, `WRITEUP_DIR` and the Makefile's other path and text values are taken
  as they are written. Before, make or the shell ran code in them, and a chapter `01_cost$5.md` was looked up
  as `01_cost.md`. A value such as `WRITEUP_OUTPUT='$(WRITEUP_DIR)/x.pdf'` is no longer expanded either.
  Each value arrives as one word, so a `WRITEUP_TIMEOUT` or `CC_MODEL` of several words no longer splits, and
  the project's `plantuml_render` gets every command-line variable as it was written.
  `make writeup` refuses a diagram whose name holds a character that a shell or make reads as code, because the
  project's `plantuml_render` recipe would run it. README and skill name that target and `SKIP_PUML=1`.
- **docs-generator** 1.0.12: a chapter path or `WRITEUP_DIR` that starts with a dash is taken as a path. Before,
  pandoc read it as an option, so `WRITEUP_DIR=--lua-filter=x` ran a project file as Lua. `make writeup` checks
  all diagram names before the content step and before it renders the first diagram.
- **workspace-setup** 1.13.1, **workspace-sandbox** 1.11.1: the `agentic-ci` rule says that after a fix only the
  AI review may be limited to the delta. The owner's approval is still needed for the new head.
- **JSON check in `make validate`**: it now fails on a broken JSON file and names it. Before, `find` ignored
  the exit code of the check, so the target printed the error and still passed.

## [4.0.0] - 2026-12-15

### Added

- **gha-dev** 1.3.0: `scripts/merge-pinned.py`, the serial squash-merge lane pinned to each PR's reviewed
  head, with unit tests. It updates a behind branch once on strict repos and accepts the new head only as a
  merge of the reviewed head with a base commit. It judges the checks itself (required contexts by name and
  app id, every check green, no GitHub Actions suite still queued, the diff matching the reviewed one per
  file and in order, both diffs read as bytes at their pinned commits; a line inside a change block
  without a hunk prefix stops it), stops when no check is expected at all, and stops on workflow runs that
  failed before
  any job unless
  `--allow-jobless-failures` is given (seen on bot-opened PRs, where only CodeFactor reports and the merge
  state is UNSTABLE). `--dry-run` decides without changing anything. The `test-check-mechanical-pr`
  workflow now runs every `test_*.py` in `plugins/gha-dev/scripts`.
- **Post-compaction reminder** (workspace-setup 1.10.0, workspace-sandbox 1.8.0): a `SessionStart` hook with
  matcher `compact` (`.claude/scripts/compact-reminder.sh`) points to the newest `docs/plans/` file and
  restates the standing rules once after each compaction, instead of on every prompt.
- **cc-meta owner commands** (cc-meta 1.20.0): `/cc-meta:go`, `/cc-meta:done`, `/cc-meta:wrap` and `/cc-meta:salvage`,
  owner-only (`disable-model-invocation: true`) shortcuts for the most frequent session prompts:
  proceed under the rules, close out a task, wrap up a session, salvage background tasks.
- **provenance-first rule**: `.claude/rules/provenance-first.md`, for products that show figures or
  facts from outside sources. A model never produces the figure itself (a source or no answer), every
  shown fact carries its source link, check date and terms, and kinds the source keeps apart are never
  blended. No plugin deploys it; like the other estate rules it is consumed by symlinking it into
  `~/.claude/rules/`.
- **design-to-pages** (0.1.0, new plugin, draft; renamed from `pages-ops` before its first release, since it will grow into the whole Claude Design to Cloudflare Pages pipeline, see #236): skill `syncing-design-snapshot` syncs a Claude Design page
  template into a repo's static-site snapshot and re-applies the repo's own patches. Each patch reads
  `applied`, `carried` or `FAIL`; any `FAIL` writes nothing; a deletion patch can carry a guard phrase.
  `scripts/sync_template.py` is stdlib, with unit tests; an example project config
  (`examples/project.config.example.py`) is loaded by the tests, and the `Test design-to-pages` workflow runs
  them on PRs that touch the plugin.
- **review-tiers rule** (workspace-setup 1.9.3, workspace-sandbox 1.7.3): new shared rule
  `.claude/rules/review-tiers.md` ties review effort to what the diff can break. Tier 1 needs no AI
  reviewer (a deterministic check for workflow pin bumps by trusted bots), tier 2 is one mid-tier reviewer
  (every lock-file or manifest bump included), tier 3 one strongest-model reviewer with a time-boxed brief;
  fix rounds review only the delta; merges pin the reviewed head commit.
- **gha-dev** (1.2.8): `scripts/check-mechanical-pr.py` is the tier-1 check for workflow pin bumps (stdlib,
  with unit tests). It passes trusted-bot PRs only, with a clean merge state, a non-empty green check list
  and an unmoved head. The diff is read as bytes split on newlines; each removed `uses:` line must pair
  with an added line in the same change block that differs only in SHA and tag, the tag stays in the same
  major and does not go lower, and the SHA is the tag's commit. Renames, copies, mode changes, binary
  files, control or separator characters, files outside the PR file list and 100 or more files fail; a
  root `CHANGELOG.md` or a new `changelog.d/*.md|rst` fragment may ride along. Lock-file bumps are tier 2.
- **planning** (1.1.4): `triaging-issues` gains an "Open PR inbox" section: which PRs to fold, which to
  skip, and how to list them with `gh search prs --involves`.
- `.github/scripts/check-skill-frontmatter.py` (stdlib, with unittest tests), run by
  `check-skill-integrity.yaml`: fails when a SKILL.md nests an enforced Claude Code frontmatter
  field under `metadata:` (at any indent, quoted or flow-style) or leaves `argument-hint` unquoted.
  Enforced so far: `argument-hint`, `allowed-tools`. `__pycache__/` is now git-ignored. `.claude/rules/skill-authoring.md` gains a "Frontmatter fields" section.
- **memory-hygiene** (0.1.0, new plugin): `consolidating-memory` skill cleans a project's auto memory in a
  background subagent (back up, verify facts against the repo and recent sessions, fix, merge, delete obsolete
  entries, keep `MEMORY.md` a one-line-per-memory index). A `SessionStart`/`SessionEnd` hook asks for a pass on
  the `schedule` option: `weekly` (default), `daily`, `monthly`, `session-start`, `session-end`, `compact` or
  `off`; `mode` `auto` (Claude runs it) or `remind` (reminder only). Schedule tests run in CI.

- **CI: read-once tests** (`.github/workflows/test-read-once.yaml`): runs `.claude/scripts/read-once/test.sh` on PRs
  that touch the read-once hook, so a regression fails before merge (plan 0001 row 36, from the #293 review).
- **rules/ci-status-checks.md**: a required check that never reports (app not enabled, or a run
  stuck "in progress") blocks merge and auto-merge for good; confirm a check reports before
  requiring it. `workspace-setup` 1.7.4, `workspace-sandbox` 1.5.4.
- **rust-dev** 1.1.0: best-practices reference gains sections on manifest lints, hostile-input tests,
  dependency checks, WebAssembly and determinism (integer state, no `HashMap` iteration, golden hash
  native and in wasm, `u64` as signed `BigInt`), and a table of canonical sources; the pre-commit
  checklist gains two items. Reviewing copy synced.
- **Shared rules** (`unattended-execution.md`): never write operator commands (protection-bypass
  merge flags, token-unsetting wrappers) into repo files; keep them in private memory. Patch bumps:
  workspace-setup (1.7.3), workspace-sandbox (1.5.3).

- **cc-meta** (1.17.0, #48): `synthesizing-cc-bigpicture` reads `goals.json` from a local qte77/qte77
  checkout and renders a Goal Progress section (one line when no goals are defined).
- **cc-meta** (1.18.0, #126): Stop hook reminds you once per session to run `/handing-off-session`
  when the working tree has uncommitted changes (`systemMessage`, no token cost; disable with
  `CC_META_HANDOFF_REMINDER=0`).
- **sh-dev** (1.0.0, #127): new plugin — `implementing-shell` (Bash conventions, ShellCheck) and
  `testing-shell` (BATS). **gha-dev** (1.2.6): lists sh-dev as a companion and points its BATS section
  at it.
- **CI**: new `PR Gate` workflow runs `mkdocs build --strict`, `make check_sync` and `make validate`
  on every PR (#247).
- **CI**: the docs deploy verifies the live GitHub Pages URL (index 200 and `build.txt` equal to the
  commit SHA, with retry) and fails on an error or a stale page (#248).

### Changed

- **Settings templates guard AGENTS.md and deny edits to CLAUDE.md, CODEX.md and GEMINI.md**
  (workspace-setup 1.12.0, workspace-sandbox 1.10.0): in `settings-base.json` and
  `settings-sandbox.json` the `ask` entry `Edit(CLAUDE.md)` becomes `Edit(AGENTS.md)`, because the
  estate is retiring CLAUDE.md files in favour of AGENTS.md. `deny` gains `Edit(CLAUDE.md)`,
  `Edit(CODEX.md)` and `Edit(GEMINI.md)`, so the built-in file tools cannot create or edit those
  files (Edit rules also cover Write). A bare filename matches at any depth under the working
  directory, so nested copies are covered too. `Bash(mv:*)` stays in `ask`: neither plugin ships
  an `mv` guard hook, so the prompt is the one check on moves that the templates bring. Only new copies of the templates change. The setup
  script copies a template only when no `.claude/settings.json` exists, skips a git-tracked one,
  and otherwise merges only `permissions.allow`, so existing settings files keep their current
  `ask` and `deny` lists.

- **unattended-execution rule split** (workspace-setup 1.11.0, workspace-sandbox 1.9.0):
  `unattended-execution.md` keeps per-milestone discipline, quality gates and context economy;
  plan artifact, arc shape and compaction setup move to the new `unattended-execution-arc.md`,
  which loads only when a file under `docs/plans/` is touched. Phase B gains a fallback when no
  dialog tool exists and points to `claim-verification.md` for checking facts. Rules deploy
  copy-if-not-exists: a repo that already has `.claude/rules/unattended-execution.md` keeps the
  old full text and also gets the arc file, so plan sections appear twice until the old copy is
  deleted.
- **claim-verification rule**: the compaction line names where to check (`git log`, the PR or
  issue, the API).
- **`.claude/rules/claim-verification.md`** (no plugin ships it; consumed by symlink): two new gate
  lines. Before dismissing a claim or finding, try to prove it true and say what was checked; after
  a compaction, check authorship and history at source before telling anyone.
- **Owner decisions go through the question dialog** (workspace-setup 1.10.2, workspace-sandbox
  1.8.2): `unattended-execution.md` Phase B now says how the owner sitting collects decisions: one
  question per item, each standing alone with a short summary, the recommended option first and
  the next step for each answer, facts checked at source before asking, no private names.
- **unattended-execution rule** (workspace-setup 1.9.9, workspace-sandbox 1.7.9): the progress
  report now has a visible trigger: every message that closes a task or milestone ends with a
  `Status:` block, replacing "run this audit by default, unasked".
- **unattended-execution rule** (workspace-setup 1.9.8, workspace-sandbox 1.7.8): new Context
  economy bullet "Scripts go in files": scripts, probes and multi-line edits are written to a file
  with the Write tool and run from there, never as heredocs, here-strings or multi-line inline code
  on the Bash line (overrides the harness hint to use heredocs). Promoted from `AGENT_LEARNINGS.md`.
- **docs-governance** 1.6.6: `make sync` pulled the current qte77 doc-structure canon into the
  CONTRIBUTING templates (the AGENTS.md row drops "`CLAUDE.md` loads the same"); the workspace-setup
  and workspace-sandbox governance copies follow.
- Re-pinned the qte77/.github reusable workflows (`bump-version.yml`, `publish-release.yml`, `tag-release.yml`) from v0.1.2 to the v0.1.3 tag commit: the bump stops when the base branch moved after its checkout (qte77/.github#82); Release notes drop a trailing `---` separator (qte77/.github#84)
- **unattended-execution rule** (workspace-setup 1.9.4, workspace-sandbox 1.7.4): trimmed from 10.3 KB to
  5.9 KB, as the rule loads on every request. The UI e2e section moved to the path-scoped
  `unattended-execution-ui.md`. Compaction guidance now sets `CLAUDE_CODE_AUTO_COMPACT_WINDOW=200000`
  and warns against combining it with `CLAUDE_AUTOCOMPACT_PCT_OVERRIDE=50` (compacts at 100K). The
  settings templates still set the 50% override; follow-up.

- CI: new `test-check-mechanical-pr` workflow runs the `gha-dev` `check-mechanical-pr.py` unit tests on
  PRs that touch the checker or its tests (they only ran locally before). No plugin files changed.
- Devcontainer Node feature pinned to `"version": "24"` (was the feature default, `lts`), so the dev environment matches the Node 24 estate target.
- **unattended-execution rule** (workspace-setup 1.9.3, workspace-sandbox 1.7.3): every goal, loop or stop
  condition lists an owner pause as an exit, and the session records the pause point in the plan's
  opening status before stopping. A paused session otherwise matches neither gate and keeps being re-driven.
- **All 66 skills with an `argument-hint`** (26 plugins plus `.claude/skills/committing-staged-with-message`):
  `argument-hint` moves from `metadata:` to the top level and is quoted, so Claude Code shows it in
  autocomplete (it ignored the nested key, and 48 unquoted values parsed as YAML lists).
  Nested `metadata.allowed-tools` (69 skills) is renamed `metadata.intended-tools`: owner decision,
  no hoist, so no tool is pre-approved and behaviour is unchanged; the docs reserve the old name.
  `context`, `agent`, `model` and `disable-model-invocation` stay nested pending owner decisions
  (plan 2026-09-24-0001 row 31). Patch versions bumped for the 26 plugins.
- **commit-helper** (1.2.3), **ralph** (1.0.7), `.claude/skills/committing-staged-with-message`:
  `disable-model-invocation: true` moves from `metadata:` to the top level in 5 skills, so Claude Code
  honours it: `creating-pr-from-branch`, `committing-staged-with-message` (plugin and `.claude` copy),
  `generating-interactive-userstory-md` and `generating-prd-md-from-userstory-md` are now invoked only
  by the user, not by the model. `check-skill-frontmatter.py` enforces it. `context`, `agent` and
  `model` stay nested pending owner decisions (plan 2026-09-24-0001 row 31).
- **workspace-setup** (1.9.1), **workspace-sandbox** (1.7.1): the settings templates no longer set `ENABLE_CODE_SECURITY_REVIEW` `0`; the security-guidance plugin's LLM security review is back on by default. Its commit reviews ran in practice and caught real bugs on the day the opt-in shipped, which outweighs the small per-prompt hook cost. Set `ENABLE_CODE_SECURITY_REVIEW` `0` in project or local settings to opt out.
- **workspace-setup** (1.9.0), **workspace-sandbox** (1.7.0): the settings templates set `ENABLE_CODE_SECURITY_REVIEW` `0`, so the security-guidance plugin's LLM security review is opt-in (the templates do not enable that plugin; the key only matters where it is enabled). Where no API credentials reach the plugin that review never runs, yet the prompt hook still lists untracked files on every prompt. Turning the review off removes that listing; the plugin's tracked-file baseline snapshot still runs on each prompt, so the hook can still be slow (it runs under the 30 s default for `UserPromptSubmit` command hooks). Pattern warnings stay on. To opt in, set `ENABLE_CODE_SECURITY_REVIEW` `1` in project or local settings and make sure credentials reach the plugin (see the plugin README's credentials section; the template's `CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC` `1` withholds a Claude Code sign-in from plugin hooks). The setup hooks copy a template only when `.claude/settings.json` is missing, so existing repos keep their settings until changed there.
- **workspace-setup** (1.8.2), **workspace-sandbox** (1.6.2): shared rule `unattended-execution.md` § Quality gates adds "a monitor step fails on any exit code it doesn't expect" (unknown exit codes, an empty expected report and skipped sources fail or warn visibly, never a quiet green run). Promoted after a third green-but-did-nothing run in qte77/ai-agents-research (#837).
- **`statusline.sh`** (workspace-setup 1.8.0, workspace-sandbox 1.6.0): the context field now reads
  `ctx:46% used·compact@50%`, the share of the window in use and the share at which compaction
  fires (from `CLAUDE_AUTOCOMPACT_PCT_OVERRIDE`, else the observed 16.5% buffer), with `!` when at
  most 3% usable is left; it replaces `ctx(free):.NN`. Colour thresholds are unchanged. The world
  clock is unchanged. The `unattended-execution` rule now recommends 50 for
  `CLAUDE_AUTOCOMPACT_PCT_OVERRIDE`, matching the templates.
  New regression test `.claude/scripts/statusline-test.sh`, run by `test-statusline.yaml`.
- **workspace-setup** 1.8.1, **workspace-sandbox** 1.6.1: the READMEs document the two `env`
  defaults the settings templates ship, `BASH_MAX_OUTPUT_LENGTH` `15000` and
  `CLAUDE_AUTOCOMPACT_PCT_OVERRIDE` `50`, with a link to the Claude Code env-vars docs.
- **`deploy-mkdocs-ghpages.yaml`**: `pages: write` and `id-token: write` move from the workflow level
  to the `deploy` job, the only job that uses them (CodeFactor flagged them as overly broad).
- **Settings templates** (`settings-base.json`, `settings-sandbox.json`) and this repo's
  `.claude/settings.json`: `env` adds `BASH_MAX_OUTPUT_LENGTH` `15000` and
  `CLAUDE_AUTOCOMPACT_PCT_OVERRIDE` `50` next to the existing keys. The setup hooks still copy
  settings and the statusline only when missing, so existing repos are updated separately.
- **`unattended-execution` rule** (workspace-setup 1.7.5, workspace-sandbox 1.5.5): compaction
  guidance corrected against the current docs (threshold 60 plus an output cap in user-level `env`;
  re-onboard with a `SessionStart` hook on matcher `compact`, which `PreCompact` cannot do); new
  bullets on waiting through notifications instead of polling, serial merges with a changed-lines
  check on strict repos, running the milestone audit by default, and wording `/goal` conditions so
  the owner-approved end state can satisfy them.

- `.github/workflows/issue-triage.yaml`: gha-issue-triage v0.6.0 → v0.7.1 (reads `AGENTS.md` as repo
  context when there is no `CLAUDE.md` or it imports one; decide-shadow shows `relevance_score` as a 1–10
  level and logs the raw score).
- `tag-release.yaml`, `bump-version.yaml` and `publish-release.yaml` re-pinned from
  `qte77/.github@613b950` to `qte77/.github@a32769a` (main, 2026-11-12, qte77/.github#64). Inputs
  used by these callers are unchanged at the new pin.
- Release workflows (`bump-version.yaml`, `tag-release.yaml`, `publish-release.yaml`) re-pinned to the `qte77/.github` v0.1.2 tag commit in tag form (`@aeef158f…  # v0.1.2`), so Dependabot can follow qte77/.github releases (#316). The called files are unchanged except `bump-version`, which gains the optional `scriv_pin` input (not used here).

- Per-skill `last-verified-cc-version` removed from 22 SKILL.md files; the README **Compatibility**
  line is the single tested-against statement (#187). Patch bumps: backend-design, cc-meta,
  codebase-tools, docs-generator, embedded-dev, makefile-core, mas-design, python-dev, rag-core,
  tdd-core, website-audit.
- **website-audit** (1.2.9): `verifying-design-canvas` describes its verified-example reference
  by role instead of naming the project.

### Removed

- **Breaking, cc-meta** (1.19.0, #157, #267): the `orchestrating-parallel-workers` skill is removed.
  Anything that invokes it by name should use the Agent tool's native parallel and background
  dispatch, which covers the same work. **planning** (1.1.2): `triaging-issues` no longer points
  to it.

### Fixed

- **Hook commands quote the plugin path** (workspace-setup 1.10.1, workspace-sandbox 1.8.1): the
  setup and read-once hook commands now quote `${CLAUDE_PLUGIN_ROOT}`, as the post-compaction
  reminder already does, so they run when the plugin is installed under a path with spaces.
- **statusline `compact@`** (workspace-setup 1.9.7, workspace-sandbox 1.7.7): now follows
  `CLAUDE_CODE_AUTO_COMPACT_WINDOW` (k/M suffixes, 100K minimum, capped at the model's window) and
  puts compaction about 33K tokens below the window, instead of a fixed 16.5% of the model's
  window. With a 200K window on a 1M model it showed `compact@84%`; it now shows `compact@17%`.
  The 33K figure is observed (about 167K with a 200K window on Claude Code 2.1.332, and the
  documented 967K on a native 1M window); the docs state no default buffer. Free space for the
  colours and `!` is counted against the window.
- **Compaction settings** (workspace-setup 1.9.6, workspace-sandbox 1.7.6): the settings templates,
  this repo's settings, both READMEs and the unattended-execution rule now set
  `CLAUDE_CODE_AUTO_COMPACT_WINDOW=200000` and no longer set `CLAUDE_AUTOCOMPACT_PCT_OVERRIDE`. The
  1.9.5/1.7.5 revert put the percentage back; with a window set at user level it stacked to about
  100K again. One knob, never both. Supersedes the entry below.
- **unattended-execution rule** (workspace-setup 1.9.5, workspace-sandbox 1.7.5): reverted the
  compaction guidance from 1.9.4/1.7.4 to `CLAUDE_AUTOCOMPACT_PCT_OVERRIDE=50`. Setting
  `CLAUDE_CODE_AUTO_COMPACT_WINDOW=200000` alongside the existing 50% override compacted at about
  100K and thrashed (ai-agents-research#1159, reverted in #1161).

- **gha-dev** 1.2.9: `check-mechanical-pr.py` now fails a bump to a prerelease or suffixed tag
  (`# v4.2.0` to `# v4.2.0-rc1`) and a read workflow section with no changed line, names the
  rejected file accurately, and has regression tests for the hunkless-section, empty-context-line
  and 100-file cases; the README says lock-file and manifest bumps are not checked.
- **memory-hygiene** 0.1.2: `memory-hygiene.sh done <dir>` and `paths <dir>` treated a memory
  directory (`<config>/projects/<key>/memory`, for example the path named in the SessionStart
  context) as a project directory, so a finished pass was recorded under a wrong key and the
  schedule never saw it. Such a directory, given absolute, relative or through a symlinked config
  dir, is now resolved and used as the memory dir.

- **`statusline.sh`** (workspace-setup 1.8.0, workspace-sandbox 1.6.0): fields from the status
  JSON split only on tabs, with control characters scrubbed; a space in the directory name shifted
  every later field.
- **README / manifest drift** (plan 0001 row 29): `plugin.json` and `marketplace.json` descriptions now match for
  cpp-desktop (1.0.4), ralph (1.0.5), mas-design, docs-generator, tdd-core and security-audit. `auditing-code-security`
  lists `Workflow` in its `allowed-tools`, matching its Workflow Mode (security-audit 1.2.4). The codebase-tools README no
  longer claims context compaction (that is cc-meta's `compacting-context`; 1.4.7). The cc-meta README documents its
  MEMORY.md SessionStart seed hook (1.19.2). The docs-governance README explains `rules/frontmatter-convention.md`, and
  `enforcing-doc-hierarchy` now points at it by a path that resolves (1.6.4).
- **read-once hook** (workspace-setup 1.7.7, workspace-sandbox 1.5.7): when the TTL ran out the hook
  let the read through but kept the old diff-mode snapshot, so the next changed-file diff compared
  against content from before that read; it now refreshes the snapshot there too. READMEs now say a
  hard link to a secret file is still snapshotted (it has its own name) and that the hook silently
  does nothing without `jq`, `md5sum`, `realpath` or `stat` (stock macOS has no `md5sum`). `test.sh`
  adds the TTL case, relative symlinks, a symlink loop and a symlink to a directory (33/33) (#291).
- **CodeQL workflow**: the `github/codeql-action` pins (`33d7b85`) were labelled `# v3`, but that
  commit is `v4.39.3`; the comments now name the real version.
- **README / marketplace.json**: `cc-voice`'s STT was still marked "planned" in the README while
  `marketplace.json` already said "functional" — reworded to match. Its external source repo was
  renamed `qte77/cc-voice-plugin-prototype` → `qte77/cc-senses-plugin`; updated the README link and
  the `marketplace.json` `source.repo` pointer.
- **README**: "Full setup" install list was missing `readme-generator`, `web-recon` and
  `website-audit` (present in the main plugin table and in `marketplace.json`, absent from the
  copy-paste install block).
- **python-dev** (2.1.8): README and setup-script comment said `settings.local.json` is copied only
  when missing; since #260 an existing file gets the uv `permissions.allow` entries merged in.
- **web-recon** (0.1.2): README gained the `claude plugin install` line the other plugins have.
- **CONTRIBUTING**: documents the `CF_WORKERS_AI_TOKEN` and `LLM_BASE_URL` secrets that
  `issue-triage.yaml` needs.

- `.gitignore` lists `.claude/settings.local.json`, which was ignored only by the machine-wide global git ignore
- **research-monitor** workflow: `gh issue create --label "research-sync"` failed every scheduled
  run because the label was never created; the job now runs `gh label create research-sync --force`
  first, so it self-heals without manual setup.

### Security

- **workspace-setup** 1.9.2, **workspace-sandbox** 1.7.2: the SessionStart hook no longer edits a
  git-tracked `.claude/settings.json`. Merging the plugin's `permissions.allow` into a tracked file
  dirtied the repo on every session and could get personal pre-approvals committed to public repos.
  A tracked file is left alone and nothing else is written; the hook prints one warning line. The
  check fails closed: the path is resolved first (a symlinked `.claude` or `settings.json` is checked
  at its target), and only "no repository above it" or git's clean "not tracked" answer allows a
  write. Any other git problem (git missing, dubious ownership, corrupt index) counts as tracked, so
  the file is neither merged nor recreated. So does an exported `GIT_DIR`, `GIT_WORK_TREE` or
  `GIT_INDEX_FILE` (it can point git at another repository), and so does a missing GNU `realpath -m`
  (GNU coreutils, not on stock macOS): in those cases the whole settings step is skipped, even for an
  untracked or absent file. Otherwise untracked, missing, or outside-git behaviour is unchanged.
  Cleanup for checkouts touched by the old hook: `git restore .claude/settings.json` (this also
  discards your own uncommitted edits to that file). New regression
  test `.claude/scripts/setup-settings-test.sh` (25 cases per hook, git config isolated), run by
  `test-setup-settings.yaml`.
- **`statusline.sh`** (workspace-setup 1.8.0, workspace-sandbox 1.6.0): `CLAUDE_AUTOCOMPACT_PCT_OVERRIDE`
  and `remaining_percentage` were interpolated into `awk` program text, so a value such as
  `0;system("id>file")` ran as code. Values now reach `awk` only as `-v` data after a numeric check.
- **read-once hook** (workspace-setup 1.7.6, workspace-sandbox 1.5.6): the cache moved from a
  world-default `${TMPDIR:-/tmp}/claude-read-once-<session>` to a per-user
  `claude-read-once-<uid>/<session>` under `$XDG_RUNTIME_DIR` (else `$TMPDIR`, else `/tmp`), created
  with `umask 077` and forced to mode 700. The hook and `compact.sh` do nothing (never block Read,
  never delete) when a cache dir is a symlink or owned by another user. Diff-mode snapshots are
  written with `install -m 600` and skip secret-like files (`.env*`, `*.pem`, `*.key`, `*.p12`, `*.pfx`, `id_*`,
  `*credential*`, `.netrc`, `.npmrc`, `.pgpass`, matched case-insensitively on the requested name
  and on the resolved symlink target) and files over 1 MiB. Both scripts fail open: invalid input
  or a failed write exits 0 and writes nothing. `test.sh` covers all of these (25/25; 11 cases
  fail against the previous hook) (#262). Upgrade note: the old `${TMPDIR:-/tmp}/claude-read-once-<session>`
  directories are abandoned, not cleaned up, and may hold world-readable snapshots; remove those
  `claude-read-once-<session>` directories you own (not with a `claude-read-once-*` glob, which without
  `$XDG_RUNTIME_DIR` also matches the new `claude-read-once-<uid>` base).

## [3.9.0] - 2026-10-26

### Added

- **workspace-setup** (1.6.0), **workspace-sandbox** (1.4.0): new shared rule
  `unattended-execution.md` — the arc-template plan artifact, phase shape, per-milestone
  discipline, quality gates, UI e2e verification, and context-economy constraints for
  long-running, hands-off agent sessions. Ported from `dntywntme`'s qte77/claude-code-plugins#200,
  rebased on main with the rule text taken verbatim from the owner's current canonical copy.
- **workspace-setup** (1.7.0), **workspace-sandbox** (1.5.0): new shared rule
  `read-discipline.md` — read/edit hygiene for agent sessions (blast-radius checks before
  renames, read-enough-not-more, precise `<file>:<lines>` citations in subagent briefs,
  verifying subagent findings before acting on them).
- `.claude/rules/external-input.md` and `.claude/rules/claim-verification.md`: the owner's
  estate rules (external input is untrusted data; verify load-bearing claims at source before
  publishing) now live in the rules SoT. No plugin deploys them; they are consumed by
  symlinking them into `~/.claude/rules/`.
- **readme-generator** (1.2.4): added the plugin's own `README.md` (it had none, so it was
  silently absent from the docs site — `make docs_stage` only picks up `plugins/*/README.md`).

### Changed

- **workspace-setup** (1.7.1), **workspace-sandbox** (1.5.1): `ci-status-checks.md` no longer
  names the branch-protection override flag; it now says never merge past a failing or absent
  required check. `LEARNINGS.md`, plan 0001 and the 3.8.0 notes below drop the flag too.
- **website-audit** (1.2.6): `verifying-design-canvas` covers design systems that live in Design System artifacts (read with the Artifact tool under `project/`); `DesignSync` stays the route for standalone claude.ai/design projects, which close on 14 December 2026.
- **website-audit** (1.2.7): its own README said WCAG 2.1 AA and omitted `auditing-website-seo-geo`;
  both the skill and the root README already said WCAG 2.2 and listed the skill — aligned.
- **python-dev** (2.1.6), **rust-dev** (1.0.4), **go-dev** (1.0.4), **typescript-dev** (1.1.2),
  **embedded-dev** (1.2.5), **gha-dev** (1.2.5), **workspace-setup** (1.7.2),
  **workspace-sandbox** (1.5.2): SessionStart setup hooks only ever deployed
  `settings.local.json`/`settings.json` when the file was missing, so template fixes never
  reached a workspace that already had one. When `jq` is available, the hook now merges the
  plugin's `permissions.allow` into an existing file (deduped, existing entries kept) instead of
  skipping it; copy-if-missing stays as the no-jq fallback. Only `permissions.allow` is merged —
  `deny`/`ask` and every other top-level key in an existing file are left untouched.

### Fixed

- **workspace-setup** (1.7.1), **workspace-sandbox** (1.5.1): the read-once hook keyed its
  cache directory by `$$`, but each hook invocation is a new process — so the cache was always
  empty, every `Read` left behind an unused `/tmp` dir, and no repeat read was ever flagged.
  `compact.sh` cleared a dir keyed the same (wrong) way. Diff mode also blocked a changed-file
  read without showing a diff (it diffed against `/dev/null`). Both scripts now key the cache by
  the hook's `session_id`, and diff mode compares against a snapshot taken at the prior read.
  Added a regression test (`.claude/scripts/read-once/test.sh`, 5/5 against the fix vs. 2/5
  against the prior version). Both README `read-once hook` sections dropped the unverified
  "~40% reduction" figure — no benchmark backs it, and the mechanism never actually fired before
  this fix.
- **python-dev** (2.1.5): `setup-python-dev.sh`'s scaffold deploy copied every
  `scaffold/workflows/*.yaml` into `.github/workflows/`, so `dependabot.yaml` — which is
  Dependabot config, not a workflow — landed there too (already correctly deployed to
  `.github/dependabot.yaml` by a separate step). Excluded it from the workflow-copy loop.
  README now documents the full `.scaffold=python` deploy set; `plugin.json`/`marketplace.json`
  descriptions aligned to match.

## [3.8.0] - 2026-09-25

### Added

- **CI**: `check-readme-inventory.yaml` (+ `make check_sync`) fails a PR when README's
  "N plugins, M skills, K agents" line or its plugin table drifts from `marketplace.json` and the files
  on disk — it drifted three times in arc 0001.
- **README**: link to the docs site ([qte77.github.io/claude-code-plugins](https://qte77.github.io/claude-code-plugins/)), live since
  the Pages deploy fix (#214).
- **planning** (1.1.0): new `triaging-issues` skill (#179) — read-only GitHub issue triage: cluster
  by concern, score ROI × effort × risk from the actual code, output a P0–P3 plan with execution
  order, quick wins, and close candidates that each need file-level evidence. Ported from
  polyfetch-scrape's `/analyze-issues`.
- **commit-helper** (1.2.0): `creating-pr-from-branch` finds PR templates in any local location/case
  and falls back to the owner-level `<owner>/.github` default (#161) — GitHub applies that one only in
  the web UI, never to `gh pr create --body`.
- **workspace-setup** (1.5.4), **workspace-sandbox** (1.3.14): new shared rule `ci-status-checks.md`
  (#192) — clear a stuck `CodeFactor: ERROR` by updating the branch from main, never with empty
  "nudge" commits; never merge past a failing/absent check. Promoted from qte77/qte77
  `AGENT_LEARNINGS.md` (compound-learning step 3).
- **docs-governance** (1.6.2): `frontmatter-convention` rule gains an **ADR Exception (MADR 3.x)** —
  `docs/adr/` uses `## More Information` and bare `- name: <url>` sources (#160; upstreamed from
  doc-pipeline-engine's local carve-out).
- **cc-meta** (1.16.0): new `cross-checking-research` skill + bundled `workflows/research-cross-check.js`
  (#180) — bidirectional consumer-repo ↔ research-hub cross-check (pull cites/adoptions, push drafted
  findings). Paths are required args; no hardcoded repo defaults; read-only agents.
- **Release workflows**: `bump-version.yaml`, `tag-release.yaml`, `publish-release.yaml` call the
  shared `qte77/.github` reusables for the root marketplace version; `.bumpversion.toml` bumps
  `metadata.version`, the README badge, and rolls `[Unreleased]` into a dated section. See
  CONTRIBUTING.md "Releases". New `make docs_stage` target.
- **web-recon** (0.1.0): new plugin — `web-recon` skill drives the
  [web-recon-kit](https://github.com/qte77/web-recon-kit) harness for authorized web/API
  attack-surface assessment (passive enumeration, auth-posture matrix, BOLA/BFLA, cron checks),
  with a mandatory authorization gate.
- **website-audit** (1.2.3): `verifying-design-canvas` — trimmed the frontmatter description to
  the repo's 250-char cap (was 366), added a "Related skills" note distinguishing this
  verification skill from the built-in `artifact-design`/`artifact-diagramming`/
  `artifact-capabilities` creation skills, and named `polyfetch` (this repo's own e2e substrate,
  per `.claude/rules/unattended-execution.md`) explicitly instead of a generic "polyfetch-style"
  hedge.
- **website-audit** (1.2.2): `verifying-design-canvas` — added publishing comparison screenshots
  as a viewable page (embedded base64, captioned per specific claim) as an explicit technique for
  step 7 ("Report precisely"): a screenshot opened via the Read tool renders for the model only, so
  in a CLI session a human reader never sees it no matter how precisely it's described in text —
  confirmed on a real verification run this session.
- **website-audit** (1.2.1): `verifying-design-canvas` — folded in four lessons from a real
  design-fidelity run against a live canvas: `get_file`'s 256 KiB cap truncates silently (always
  fetch `.dc.html`, never the compiled bundle); Cloudflare's bot challenge blocks headless
  `claude.ai/design` access even with a captured session cookie + solved `cf_clearance`, so
  `DesignSync` is the only working path; a committed mirror draws static-analysis noise that
  should be excluded at the repo's scan config, not hand-fixed in a file that gets wholesale
  replaced; a "recently refreshed" note is not proof of current freshness.
- **website-audit** (1.2.0): new `verifying-design-canvas` skill — pulls a Claude Design canvas
  straight from `claude.ai/design` via the `DesignSync` tool and verifies a live deployed app
  actually matches it (theme tokens, accessibility-tree structure, every interactive role/tab
  state), rather than trusting a text-only diff or a possibly-stale published Artifact snapshot.
  Also covers capability-backed canvases: stub `window.claude` for a structural-only check, or
  fall back to an authenticated live render when the capability's actual content needs verifying.

### Changed

- **workspace-setup 1.5.5**, **workspace-sandbox 1.3.15**: settings templates now **allow** `git commit` and **ask** before
  `git push` (#183). The old `ask` commit / `deny` push rules used the inert `Bash(git:commit:*)` colon
  syntax, so they never applied; fixing them as written would have blocked push for fresh consumers.
- **`make lint_md`** runs markdownlint-cli2 0.22.0 (CI's version) over all markdown with the repo
  config, check-only (`FIX=1` to fix). New `.markdownlint.jsonc` mirrors the shared qte77/.github config
  plus the MD025 override; `make check_sync` fails if it drifts from the shared config.
- **typescript-dev** (1.1.0, #182): defaults now type-checked ESLint (`strictTypeChecked` +
  `stylisticTypeChecked` + `projectService`), a complexity gate (cyclomatic ≤ 12, `sonarjs`
  cognitive ≤ 15), and `exactOptionalPropertyTypes` (with an interop caveat). Validated in
  agenthud-agui-a2ui #113/#115/#116. **codebase-tools** (hardening checklist): TS complexity row
  reconciled (was 20, cyclomatic only).
- **#175 stability sweep**: 13 mature skills now `stability: stable` + `content-hash` (guarded by
  `verify-skill-hashes`): commit-helper 1.1.2, docs-governance 1.6.1, ralph 1.0.4 (2),
  readme-generator 1.2.2, market-research 1.0.3 (8). 52 of 67 skills are now hash-guarded.
- **workspace-setup** (1.5.2): decided not to build `~/.claude.json` rebuild-persistence — closed #203.
  Warning wording updated from "no recommended fix yet" to reflect that this is final, not pending.

### Fixed

- **CI markdown lint coverage**: the lint job only matched `*.{md,markdown}` at the repo root (8 files);
  `.markdownlint-cli2.jsonc` now adds `**/*.{md,markdown}` (229 files). The 181 pre-existing errors are
  fixed (blank lines around lists/headings/fences, code-fence languages, hard tabs, heading order);
  20 plugins patch-bumped, 16 stable-skill hashes regenerated.
- **docs-governance** (1.6.3): `frontmatter-convention` required config adds
  `"MD025": { "front_matter_title": "" }` — the rule mandates `title:` plus a matching `# H1`, which
  otherwise fails MD025 in every conforming file.
- **web-recon** (0.1.1): README "Requires" now matches web-recon-kit's current setup
  (`make setup` / `make setup-browser`); the separate polyfetch-scrape checkout is gone (missed in #194).
- **security-audit** (1.2.2): `scanning-dependencies` Python command is now
  `uv run --with pip-audit pip-audit --skip-editable --format=json`, matching the uv-first estate.
  Bare `uvx pip-audit` would audit only pip-audit's own tool env (28 pkgs vs the project's 68 in a
  test run) — a silent false negative.
- **Makefile**: recipes now fail fast (`.SHELLFLAGS := -ec`). Under `.ONESHELL` only the last line's
  exit code counted, so `make validate` passed with a broken plugin JSON and `make check_sync`
  passed with drifted copies or broken symlinks (subshell `exit 1`, bare `diff -q`).
- **workspace-sandbox** (#151): governance now ships `README.md` + `CONTRIBUTING.md` (mirrored from
  the docs-governance canon templates by `make sync_governance`, guarded by `make check_sync`), so the
  deployed `AGENTS.md` links resolve — parity with workspace-setup.
- **marketplace** (#184): removed the ghost `simplify` entry (plugin deleted in #119; `claude plugin
  install simplify@…` failed). **gha-dev** (1.2.3): companion-plugins reference now points at the
  built-in `/simplify` instead of the removed plugin.
- **CI** (#150): `compute-skill-hashes.sh --check` now fails on stable skills with no `content-hash`
  (15 of 39 bypassed the gate), and `--update` inserts a missing hash instead of silently doing
  nothing. Backfilled: cpp-desktop 1.0.2, gha-dev 1.2.2, go-dev 1.0.2, rust-dev 1.0.2,
  security-audit 1.2.1, typescript-dev 1.0.2.
- **cc-meta** (1.16.1, #155): the SessionStart seed no longer drops an untracked `MEMORY.md` into
  git working trees.
- **workspace-setup** (1.5.3), **workspace-sandbox** (1.3.12): read-once hook degrades to a no-op when
  `jq`/`md5sum`/`realpath`/`stat` is missing instead of failing every Read (#186); the 6 dead
  `Bash(git:add:*)`-style allow rules in the settings templates now use the matching
  `Bash(git add:*)` form (#183 — the `ask` commit / `deny` push rules are left for a policy decision).
- **Pages deploy** (#213): never succeeded since it was added (0/120 runs) — `mkdocs.yml` nav pointed
  outside `docs/` and at 5 deleted analysis docs. Docs are now staged into `docs/` at build time, the
  nav is generated, and the build uses `uv`. Stale counts dropped from `site_description`.
- **README**: badge 3.6.0 -> 3.7.0 (matches `metadata.version`); added the missing
  `readme-generator` and `website-audit` rows.
- **cc-meta** (1.15.3), **docs-generator** (1.0.4): quote multi-argument `argument-hint`
  values (e.g. `"[time-range] [output-path]"`) in 7 SKILL.md files — unquoted `[a] [b]` is invalid
  YAML (`expected <block end>, but found '['`), so the frontmatter failed to parse.
- **website-audit** (1.2.4): quote the `verifying-design-canvas` description — the 1.2.3 trim
  introduced an unquoted colon followed by a space (`.dc.html): theme`), which YAML reads
  as a nested mapping.
- **workspace-setup** (1.5.1): `link-claude-home.sh` now verifies the symlink actually points at the
  configured persisted target, not just that some symlink exists at `~/.claude` — a stale link (e.g.
  after a path or account change) previously read as "already linked" and was never corrected.

### Added

- **workspace-setup** (1.5.0): `scripts/link-claude-home.sh` — copyable snippet that symlinks `~/.claude`
  to persisted storage (e.g. `/workspaces` on GitHub Codespaces) so memory, sessions, settings, and
  credentials survive a container rebuild; must run from a devcontainer's `onCreateCommand` since a
  plugin hook can't bootstrap the directory it lives inside. `SessionStart` hook now warns (non-fatal)
  when it detects `~/.claude` or `~/.claude.json` isn't linked/persisted — the latter has no recommended
  fix yet, since symlinking an individual live-rewritten file is a known-risky pattern (#199 failure
  mode 1).
- **security-audit** (1.2.0): `triaging-security-report` skill — verify an external/AI-generated
  security report against the actual code before acting; four-way verdict rubric
  (CONFIRMED / OVERSTATED / FALSE-POSITIVE / FABRICATED), deployment-context severity re-rating,
  trusted-input precedents, salvage-the-kernels close-out (#188)

<!-- Pre-#37 entries (preserved) -->

- **market-research**: New plugin with 8 skills — GTM pipeline with teams mode parallel dispatch, 2x2 strategy matrix, contradiction analysis, slide deck generation
- **python-dev**: Scaffold adapter for Ralph loop (`scaffold/adapter.sh`, project templates, GHA workflows)
- **embedded-dev**: Scaffold adapter with `find -print0 | xargs -0` safe filenames
- **commit-helper**: `creating-pr-from-branch` skill — branch analysis, PR template population, approval gate, Codespaces auth handling
- **docs-governance**: New plugin (1.0.0) with `enforcing-doc-hierarchy` and `maintaining-agents-md` skills
- **cc-meta**: `synthesizing-cc-bigpicture` skill — project filter param (`[project-name] [time-range] [output-path]`), usage examples
- **cc-meta**: Auto-resolve output path — project-filtered runs write to `<project>/docs/bigpicture.md`, unfiltered to `~/.claude/bigpicture.md`
- **cc-meta**: Project-Arching TODOs & DONEs output section (from roadmap.md, CHANGELOG.md, AGENT_REQUESTS.md)
- **cc-meta**: `stats-cache.json` and `history.jsonl` as data sources for activity trajectory and session discovery
- **cc-meta**: Team inbox parsing (`teams/*/inboxes/*.json`) and subagent transcript paths
- `examples/memory/`: MEMORY.md and claude-cowork-api.md example templates
- `CODEOWNERS`: skill file ownership for content protection
- `scaffolds.json`: scaffold registry for python-dev and embedded-dev
- CI: `check-skill-integrity.yaml` + `compute-skill-hashes.sh` for content-hash skill protection
- CI: `research-monitor` GHA for tracking upstream CC changes (#19)
- Root README: cc-meta and market-research rows in Plugins table, plugin count 12 → 13, skill count 22 → 31

#### New plugins (#38-#112)

- **gha-dev**: New plugin with `creating-gha` skill for GitHub Actions Marketplace (#39); later added security settings, uv pattern, and updated action pins (#68)
- **tdd-core**: New plugin with language-agnostic TDD methodology — Red-Green-Refactor, Arrange-Act-Assert, testing strategy, shared across language plugins (#57)
- **rust-dev**: New plugin with `implementing-rust`, `reviewing-rust`, `testing-rust` skills; cargo tool permissions via SessionStart hook (#59)
- **go-dev**: New plugin with `implementing-go`, `reviewing-go`, `testing-go` skills; go tool permissions via SessionStart hook (#59)
- **cc-voice**: Submodule for E2E voice — TTS via PTY proxy (`/speak`), STT via Moonshine (`/listen` stub, functional). Originally added as `cc-tts` (#66), renamed to `cc-voice` (#67)
- **typescript-dev**: New plugin with `implementing-typescript`, `reviewing-typescript`, `testing-typescript` skills; npm/vitest permissions via SessionStart hook (#70)
- **makefile-core**: New plugin with `creating-makefile` skill — linter script + language-neutral Makefile conventions reference (#84)
- **security-audit**: New plugin with `auditing-code-security` (OWASP Top 10), `detecting-secrets`, `scanning-dependencies` skills (#87)
- **cpp-desktop**: New plugin with C++ desktop GUI skills — `implementing-cpp`, `reviewing-cpp`, `analyzing-cpp-codebase`; covers wxWidgets, GTK, Qt (#88)
- **simplify**: New plugin packaging the `simplifying-code` skill (post-review KISS/DRY/YAGNI enforcement) (#89)
- **rag-core**: New plugin with `implementing-document-indexing` skill — heading-boundary chunking, FAISS vector store, PageIndex hybrid retrieval (#100)
- **planning**: New plugin with cherry-picked `planner` agent from `affaan-m/everything-claude-code` (MIT); detailed feature/refactor implementation plans with phased steps, file-level specificity, dependencies, risks, success criteria (#111)

#### New skills in existing plugins (#38-#112)

- **docs-governance**: `maintaining-agents-md` frontmatter convention rule (#54)
- **docs-governance**: config-drift check and markdownlint integration in `enforcing-doc-hierarchy` (#82)
- **cc-meta**: `MEMORY.md` seed template + SessionStart hook for new-project bootstrapping (#69)
- **cc-meta**: `summarizing-session-end` skill + SessionEnd hook for automated session summaries (#91)
- **cc-meta**: `handing-off-session` skill — structured cross-session handoff notes in `.claude/handoffs/` (#92)
- **cc-meta**: `orchestrating-parallel-workers` skill — fan out tasks to parallel background agents with independent context windows (#93)
- **cc-meta**: `persisting-bigpicture-learnings` skill — dated snapshots in a learnings hub for compound learning (#96)
- **cc-meta**: `mining-session-patterns` skill — extract error-fix sequences, tool failure rates, and cost signals from session JSONL (#97)
- **cc-meta**: `subagent transcripts` as `synthesizing-cc-bigpicture` data source; workflow updated with dedicated bullet (#98)
- **cc-meta**: 4-tier progressive retrieval for `synthesizing-cc-bigpicture` (metadata → summaries → deep reads → full scan) in `references/progressive-retrieval.md` (#99)
- **codebase-tools**: `hardening-codebase` skill — 7-phase quality tightening workflow (audit → tighten → fix → tests → review → refactor → ship) with language-specific lint progressions and 3-agent review framework (#102)
- **readme-generator**: `auditing-readme` batch `repos` scope can now drive a bundled dynamic workflow (`workflows/audit-repos.js`) — fans the README checklist across many repos in parallel via `Workflow({scriptPath, args})`, then runs one cross-repo consistency pass. The skill gates to the workflow when the Workflow tool is available and falls back to the inline per-repo loop otherwise; workflow agents are read-only. First demonstration that a marketplace plugin can ship a dynamic workflow (referenced by `scriptPath`, since `workflows/` is not a plugin component). Plugin version 1.0.1 → 1.1.0 (#162)
- **security-audit**: `auditing-code-security` full-codebase scope can now drive a bundled dynamic workflow (`workflows/audit-owasp.js`) — fans the ten OWASP categories (A01–A10) out across read-only agents in parallel, each returning structured findings rendered with the skill's Output Format. The skill gates to the workflow when the Workflow tool is available and falls back to the inline per-category scan otherwise. Second plugin-bundled workflow; the edited stable skill gains a `content-hash`. Plugin version 1.0.2 → 1.1.0 (#164)
- **docs-governance**: `templates/README.md` — value-first README skeleton derived verbatim from the [qte77 doc-structure canon](https://github.com/qte77/qte77/blob/main/docs/doc-structure.md) with a `make check_sync` diff-guard; `templates/CONTRIBUTING.md` gains a `## Documentation hierarchy` statement. Plugin 1.4.0 → 1.5.0 (#170)
- **workspace-setup**: SessionStart deploy set now includes canon-derived `README.md` + `CONTRIBUTING.md` skeletons. Plugin 1.3.12 → 1.4.0 (#170)
- **Makefile / lychee**: `sync_canon` + `sync_governance` targets and `check_sync` diff-guards keep the canon-derived copies in sync with qte77/qte77; `lychee.toml` (mirrors shared `accept`) excludes skeleton/template files from link-checking (#170)
- **CI / canon-drift**: `.github/workflows/canon-drift.yaml` — weekly diff of the docs-governance derived templates against the qte77 canon, opening a sticky issue on drift (gives the local `make check_sync` guard CI teeth) (#170 follow-up)
- **CI / dependabot**: `.github/dependabot.yml` — weekly grouped SHA-bump PRs for GitHub Actions, keeping the SHA-pinned actions from #172 current
- **CONTRIBUTING.md** (repo root): canon-structured contributor guide that owns the `## Documentation hierarchy` statement; removes the `.lycheeignore` CONTRIBUTING.md forward-ref workaround

#### New agents (#38-#112)

- **codebase-tools**: `build-error-resolver` agent — cherry-picked from [affaan-m/everything-claude-code](https://github.com/affaan-m/everything-claude-code) (MIT, 151k stars). Build and TypeScript error resolution specialist with minimal-diff philosophy (#104, #110)

#### New infrastructure (#38-#112)

- **workspace-setup / workspace-sandbox**: context7 MCP tool permissions via SessionStart hooks (#71)
- **workspace-sandbox**: qte77 marketplace registered in base settings (#95)
- **`.claude/rules/skill-authoring.md`**: Plugin-wide skill and agent authoring conventions — <150-line SKILL.md body cap (3.3× tighter than upstream 500-line soft cap), ≤250 char descriptions with front-loaded trigger keywords, `references/` subdir mandatory, content-hash regeneration for stable skills, plugin-scoped `agents/` layout (#109, #112)
- **docs**: `cc-entry-types.md` — tool results (detached outputs) JSONL entry type added (#53)
- **gha-dev**: `python-gha-patterns.md` reference — full Python composite action walkthrough based on gha-biorxiv-stats-action (#100)
- **gha-dev**: Scaffold split — explicit shell-based (`scripts/`) vs Python-based (`src/`) layouts in SKILL.md, with cross-reference to `python-gha-patterns.md`
- **gha-dev**: `companion-plugins.md` reference — maps companion plugins (tdd-core, python-dev, simplify, security-audit, commit-helper, makefile-core) by workflow phase, plus global rules cross-reference

### Changed

<!-- Pre-#37 entries (preserved) -->

- **cc-meta**: Simplify bigpicture skill (274→156 lines) — merge 3 reasoning axes to 2, extract project filtering to single section
- **commit-helper**: Simplify commit skill — drop mandatory diff stats/symbols, allow subject-only for small changes
- **cc-meta**: Plugin version 1.0.0 → 1.1.0 → 1.2.0 → 1.3.0
- **embedded-dev**: Plugin version 1.0.1 → 1.2.0 (scaffold adapter + hooks/settings)
- All plugins: stability metadata added to plugin.json via version bumps
- **commit-helper**: Synced SKILL.md with latest conventions (#19)
- Renamed `claude-code-research` references to `ai-agents-research` (#21)

#### Refactors and docs (#38-#112)

- **License**: Migrated to Apache-2.0 (#49)
- **docs**: Root README updated with current plugin count and table (#58)
- **docs**: Markdownlint enforcement rules added (#72)
- **docs-governance**: `enforcing-doc-hierarchy` skill rewritten — generic, KISS-oriented; no longer coupled to specific project layouts (#64)
- **docs-governance**: `enforcing-doc-hierarchy` description tightened from 295 → 179 chars per skill-authoring convention (#109)
- **workspace-setup / workspace-sandbox**: `statusline.sh` deduplicated via symlinks (#81)
- **workspace-setup / workspace-sandbox**: `statusline.sh` world-clock — opt-in via `CC_WORLD_CLOCK` env var (comma-separated IANA zones, east-to-west sunrise order recommended), renders on dedicated 4th line, invalid zones marked `?<name>`. workspace-setup 1.3.7 → 1.3.8, workspace-sandbox 1.3.6 → 1.3.7
- **workspace-setup / workspace-sandbox**: `statusline.sh` world-clock live toggle — `~/.claude/world-clock` file fallback for in-session changes (env var still wins; file picked up on next render, no CC restart needed). workspace-setup 1.3.8 → 1.3.9, workspace-sandbox 1.3.7 → 1.3.8
- **workspace-setup / workspace-sandbox**: `statusline.sh` world-clock custom labels — entries support optional `Zone=Label` syntax (e.g. `America/New_York=NYC`) for terser display; bare zones still default to the city name. workspace-setup 1.3.9 → 1.3.10, workspace-sandbox 1.3.8 → 1.3.9
- **workspace-setup / workspace-sandbox / codebase-tools / cc-meta**: Shared `.claude/rules/*.md` files (`core-principles`, `context-management`, `compound-learning`) converted from `cp`-enforced copies to symlinks pointing at the repo-root SoT — same pattern `statusline.sh` already uses. Eliminates 9 duplicate files; symlink invariants enforced by `make check_sync`. workspace-setup 1.3.10 → 1.3.11, workspace-sandbox 1.3.9 → 1.3.10, codebase-tools 1.4.2 → 1.4.3, cc-meta 1.15.1 → 1.15.2
- **python-dev**: Removed BDD, enforce TDD-only testing; reference file `bdd-best-practices.md` renamed to `bdd-best-practices-future-use.md` (parked) (#94)
- **cc-meta**: Plugin version 1.4.0 → 1.15.0 across seven successive feature merges (#91, #92, #93, #96, #97, #98, #99)
- **cc-meta**: `synthesizing-cc-bigpicture` SKILL.md 195 → 128 lines — extracted Two Reasoning Axes, CC Data Sources, Output Format into `references/reasoning-modes.md`, `references/cc-data-sources.md`, `references/output-template.md` (#108)
- **mas-design**: `securing-mas` SKILL.md 252 → 68 lines; `designing-mas-plugins` 219 → 83 lines — extracted 8 reference files total (MAESTRO checklist, plugin security checklist, common vulnerabilities, threat matrix template, security testing patterns, core principles with examples, plugin implementation template, plugin testing strategy). Plugin version 1.0.1 → 1.1.0 (#107)
- **codebase-tools**: Plugin version 1.2.0 → 1.3.0 — added agents/ subdir, description broadened to include build error resolution (#110)
- **Makefile**: `statusline.sh` added to sync targets (#60)
- **cc-voice**: Version synced to 0.4.0 in marketplace (#90)
- **`.claude/rules/skill-authoring.md`**: Agents convention section added — documents `plugins/<name>/agents/<agent-name>.md` layout, host-plugin selection, README `## Agents` section requirement, cherry-pick attribution template (#112)
- **`.claude/rules/core-principles.md`**: Tightened 73 → 55 lines — kept acronym expansions (KISS, DRY, AHA, YAGNI) and added failure-mode glosses where the name alone wasn't self-evident; folded "User-Centric Principles" into the intro; merged "Reuse and Extend" + "Resolve Ambiguity" into "Match existing patterns; ask before diverging"; preserved Consistency-and-Coherence, Rigor-and-Sufficiency, High-Impact-Quick-Wins, Clarity, Actionable-and-Concrete, Root-Cause-and-First-Principles, and Touch-only-task-related-code as named bullets. workspace-setup 1.3.11 → 1.3.12, workspace-sandbox 1.3.10 → 1.3.11.
- **`.claude/rules/skill-authoring.md`**: Resolved internal contradiction on `references/` requirement — adopted conditional reading (mandatory only when extraction is triggered by the 150-line cap), consistent with the SKILL.md body-size section.
- **market-research**: Front-loaded all 8 skill descriptions with action verbs (Assess/Map/Integrate/Score/Develop/Detect/Synthesize/Generate) per skill-authoring convention; phase labels moved to suffix so ordering info is preserved. Plugin version 1.0.1 → 1.0.2.
- **ralph**: Front-loaded `generating-interactive-userstory-md` description (verb-led "Build UserStory.md interactively..."). Plugin version 1.0.2 → 1.0.3.
- **readme-generator**: `writing-readme` SKILL.md 197 → 70 lines (under the 150-line cap); extracted four README template snippets (GitHub Action, Library/Application, Account, Organization) and per-scope conventions to `references/readme-templates.md`. Description tightened from 290 → 225 chars and front-loaded with action verb. Plugin version 1.0.0 → 1.0.1.
- **readme-generator**: `auditing-readme` + `writing-readme` rewritten to the [qte77 doc-structure canon](https://github.com/qte77/qte77/blob/main/docs/doc-structure.md) — value-first order (Hero → Badges → What → How → Why → Refs → License → tail), badges License → Version → CI (static `blue` / native status, Version linked to `CHANGELOG.md`), `## Refs` not `## Resources`, front-door rule. Plugin 1.1.0 → 1.2.0 (#170)
- **docs-governance**: `enforcing-doc-hierarchy` discovery now points at the canon's `## Documentation hierarchy` statement (owned by `CONTRIBUTING.md`) (#170)
- **README**: dogfooded to the canon — What (Plugins) before How (Install), new `## Why`, How fragments collapsed into one section, `Resources` → `Refs`, badges fixed to static `blue` + Version linked to `CHANGELOG.md` (closes #170)
- **docs-governance**: `templates/CONTRIBUTING.md` now derived verbatim from the upstream `CONTRIBUTING.template.md` canon (provenance header + `@sync:begin` sentinel + `make check_sync` diff-guard), replacing the hand-written copy — closes the remote-drift gap left by #170; `enforcing-doc-hierarchy` opted into `stability: stable` (content-hash CI guard). Plugin 1.5.0 → 1.6.0 (#170 follow-up)
- **readme-generator**: `auditing-readme` C3 now requires the SPDX id in the License badge label (`License: Apache-2.0`, not bare `license-MIT`); batch Consistency Checks flag an unlinked Version badge; skill opted into `stability: stable`. Plugin 1.2.0 → 1.2.1 (#170 follow-up)
- **workspace-setup**: `governance/CONTRIBUTING.md` re-synced from the canon-derived template. Plugin 1.4.0 → 1.4.1 (#170 follow-up)

### Fixed

<!-- Pre-#37 entries (preserved) -->

- **cc-meta**: CC Data Sources tree — removed non-existent `sessions-index.json`, `session-memory/`, `todos/`; fixed teams structure (`config.json` + `inboxes/` not flat `.json`); added `activeForm`/`owner` task fields
- **cc-meta**: Workflow steps use real data sources (`history.jsonl`, `stats-cache.json`, team inboxes, project docs) instead of non-existent ones
- **cc-meta**: `cc-entry-types.md` reference rewritten with accurate schemas and examples
- **cc-meta**: Frontmatter aligned to agentskills.io conventions (`argument-hint` kebab-case, `Target` not `Query`)
- **cc-meta**: Project filter now applies to global sources (plans, tasks, teams) — plans filtered by content grep, tasks/teams by session allowlist correlation. Previously these leaked unfiltered data from all projects.
- Removed duplicate hooks manifest references from 4 plugins (#16)
- **check-skill-integrity.yaml**: Add `permissions: contents: read` (CodeQL alert fix)
- **embedded-dev**: `find -print0 | xargs -0` for safe filenames in scaffold adapter

#### Fixes (#38-#112)

- **marketplace**: Use github source for `cc-voice` plugin (installable from external repo, not local path) (#80)
- **marketplace**: `name` corrected `qte77-claude-code-utils` → `qte77-claude-code-plugins` to match every README / `gha-dev` install instruction; `gha-dev` `companion-plugins.md` examples updated. gha-dev 1.2.0 → 1.2.1
- **python-dev**: `testing-python/SKILL.md` content-hash drift from #94 merge — CI `verify-skill-hashes` would have blocked next PR; regenerated via `.github/scripts/compute-skill-hashes.sh --update` as part of #107
- **broken md links** (`lint / links` green): repaired cross-skill references in `mas-design` (`mas-security.md` ↔ `mas-design-principles.md` now use `../../<skill>/references/` paths); repointed `python-dev` `python-best-practices.md` testing links to `testing-python/references/` and dropped the BDD link (skill is TDD-only); removed the rotted EU Blue Guide URL from `embedded-dev` `compliance-standards.md`. Added `.lycheeignore` for the FCC page (HTTP/2 crawler error, valid for humans) and governance/template files that forward-reference consumer-repo `CONTRIBUTING.md`/`README.md`. Plugin versions: mas-design 1.1.1 → 1.1.2, python-dev 2.1.3 → 2.1.4, embedded-dev 1.2.2 → 1.2.3 (#163)

### Removed

- Stale analysis docs and compact plugin-dev reference (#62)
- `TODO.md` — completed 2026-03 phase plan (embedded-dev hooks + ralph `generating-prd-md-from-userstory-md` skill), `status: done` since 2026-03-13. Archived from repo root.

## [3.0.0] - 2026-03-01

### Added

- **embedded-dev**: New plugin with `auditing-pcb-design`, `checking-compliance`, `implementing-firmware`, and `tracing-requirements` skills
- **docs-generator**: `generating-tech-spec` and `generating-report` skills
- **website-audit**: WCAG 2.1 AA quick-reference checklist, Further Reading links, demo section
- **docs-generator**: Bundled pandoc toolchain (Makefile, run-pandoc.sh, setup-pdf-converter.sh), IEEE/APA/Chicago CSL styles, SessionStart prerequisite hook, `project-report-IMRaD` and `technical-doc` templates
- **mas-design**: MITRE ATLAS, NIST AI RMF, ISO 42001/23894 integration with unified cross-framework threat mapping
- AI security governance frameworks analysis (`docs/analysis/`)
- `.gitignore`

### Changed

- All 21 skills: `allowed-tools` moved from top-level frontmatter to `metadata.allowed-tools` (comma-separated)
- Marketplace and README updated for new plugins and skills
- **docs-generator**: Markdown writeups are core output; PDF export via pandoc is optional
- **docs-generator**: Single `template.md` replaced with `templates/project-report-IMRaD/` and `templates/technical-doc/`
- **docs-generator**: Templates restructured, redundant reference removed
- **mas-design**: Plugin description, keywords, and demo updated to reflect all four frameworks

### Removed

- **docs-generator**: `template.md` (replaced by multi-file templates), `references/pandoc-setup.md` (covered by Makefile help targets)

## [2.0.0] - 2026-03-01

### Added

- README.md for 7 plugins, PR template, `.gitmessage` in commit-helper references
- `ralph` plugin with `generating-prd-json-from-prd-md` and `generating-interactive-userstory-md` skills (extracted from docs-generator)
- Hooks declaration in plugin.json for python-dev, workspace-setup, workspace-sandbox
- CodeQL (auto lang detection) and MkDocs Material (pinned `<2.0`) GitHub Actions workflows
- `mkdocs.yml` with nav for all plugins, analysis docs, and changelog
- Design docs: stop hook session summaries, plugin enhancement analysis
- `make test_install` covers all 10 plugins with broken symlink check

### Changed

- All plugins standalone-installable (symlinks replaced with real copies, DRY via `make sync`)
- `docs-generator` narrowed to writeup-only (Ralph skills extracted to `ralph` plugin)
- Marketplace updated to 10 plugins
- workspace-sandbox owns sandbox-specific settings, workspace-setup owns base settings

### Removed

- `docs/best-practices/`, `plugins/_shared/scripts/deploy-references.sh`, mas-design hooks

## [1.0.0] - 2026-03-01

### Added

- Workspace-sandbox plugin for hardened settings
- Commit template and file permissions config
- Initial Claude Code plugin marketplace with python-dev and workspace plugins
- Core principles and context management rules
- LEARNINGS.md and README badges
- CHANGELOG.md

### Fixed

- Plugin structure: workspace config, rules migration (#2)
- Duplicate rules in top-level rules/ directory (#3)
- Branding generalization, workspace plugin consolidation, python-dev hook (#4)
- Relative paths for plugin source fields in marketplace (#5)
- Required top-level `hooks` key in hooks.json (#6)
- Statusline symlink replaced with actual file
- CodeFactor badge URL

### Changed

- README streamlined with actual repo URL and concise layout
