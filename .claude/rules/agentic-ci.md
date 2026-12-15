# Agentic CI

A CI job that runs an agent (`claude -p`, a vendor action, a loop such as Ralph) is allowed, but only with
the controls below. Every new one, and every change to one, is tier 3 (`review-tiers.md`).

**Premise: the job is the boundary.** Assume that hostile code runs in the agent's job. Permission rules, tool
lists and prompts lower the odds; they do not contain it.

## The workflow

- **Two jobs.** The agent job has `contents: read`, `persist-credentials: false`, `cache-mode: none` and no
  secret but its API key. Its only output is a patch or data artifact. A second job holds the write token and
  never sees the key.
- **The second job runs nothing the agent made:** no make, tests, hooks or scripts from the patched tree. It
  judges git's own parse of the applied patch against a path allow-list, and opens a PR. No auto-merge.
- **Triggers:** `workflow_dispatch` or `schedule` only, never an event that an outsider can cause. A schedule
  starts only after the owner has reviewed runs that were started by hand.
- **The key** belongs to its own spend-limited workspace. It is a secret of an environment that only the default
  branch can use, with the owner as required reviewer and admin bypass off. Only the owner may drop the reviewer.
- **Cost:** the spend limit is the hard bound; the CLI's budget flags are estimates. Also set a job timeout, a
  concurrency group, turn and cost limits per call, and a limit for the whole run.
- **Pin everything that runs:** the CLI through a lockfile, actions and submodules by commit. No piped install
  script, no `--remote`.
- **No `bypassPermissions`.** Give an explicit tool and allow list. Read only the checkout and public inputs.
- **Workflows that a pull request triggers** in that repo have no secrets, a read-only token unless a write
  scope has a stated reason, and `cache-mode: read` or `none`, before the agent job is turned on.
- **Mark the PR** with a fixed branch prefix or a label, and say in its text that an agent wrote it.

## Agent-written PRs, for sessions

This covers every branch or commit that such a job made, whoever opened the PR.

- **Before a tier 3 review has approved the PR's current head commit** (record the verdict with the commit's
  SHA): no push, branch update, close and reopen, approval of its workflow runs, or local run of its code. With
  your credentials, each of these can run unreviewed code. This overrides `ci-status-checks.md`.
- **Your own fix commit is unchecked.** The allow-list ran only when the job made the branch. Check the paths
  and modes again, and get a review of the delta before anything runs.
- **Never approve the environment deployment** that releases the key. That is the owner's step.

## Why

A validation step runs code that the agent can edit, next to the key. Reasons, flags and limits:
[agentic-ci-hardening.md](https://github.com/qte77/ralph-loop-cc-tdd-wt-vibe-kanban-template/blob/main/docs/research/agentic-ci-hardening.md).
