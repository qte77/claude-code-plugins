# python-dev

Python implementation, testing, and code review skills, deploys uv permissions via SessionStart hook.

## Skills

- **implementing-python** — Implements concise, streamlined Python code matching exact architect specifications
- **testing-python** — Writes tests following TDD (using pytest and Hypothesis) and BDD best practices
- **reviewing-code** — Provides concise, focused code reviews matching exact task complexity requirements

## Deployed files

- **settings.local.json** → `.claude/settings.local.json` — uv permissions (if uv detected: copied when missing, otherwise its `permissions.allow` entries are merged in)

When a repo's `.scaffold` file reads `python`, the SessionStart hook also deploys (all
copy-if-not-exists):

- `.scaffolds/python.sh` — Ralph Loop adapter script
- `.scaffolds/extract_signatures.py` — signature-extraction helper used by the adapter
- `.claude/rules/*.md` — testing rule(s) from `scaffold/rules/`
- `.github/workflows/{complexipy,pyright,pytest,ruff}.yaml` — CI workflows, actions pinned to commit
  SHAs. The deployed Dependabot config below keeps the pins current. A repo with its own config keeps
  them current only if that config has a `github-actions` entry
- `.github/dependabot.yaml` — dependency update config: one grouped PR a month each for Python (uv) and
  GitHub Actions (not a workflow, so it does not land under `.github/workflows/`). Skipped when the repo
  has a `.github/dependabot.yaml` or `.github/dependabot.yml`

## Install

```bash
claude plugin install python-dev@qte77-claude-code-plugins
```
