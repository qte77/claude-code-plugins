# commit-helper

Generate conventional commit messages and pull requests with approval workflow.

## Skills

- **committing-staged-with-message** — Generate commit message for staged changes, pause for approval, then commit
- **creating-pr-from-branch** — Analyze branch commits, generate PR title+body from template, push and create PR

## Hook: no private email address in commits

`hooks/scripts/mail-guard.py` runs before every Bash call. It denies `git commit`, `git push` and `gh`
when an address that is not a noreply one is in

- the command text, or a file passed as message or body;
- the author or committer the commit would use;
- the author, committer or message of a commit the push would send.

**If your git `user.email` is a normal address, Claude can't commit or push new commits with it.** Set the
noreply address from your GitHub email settings, or switch the hook off in `settings.json`:

```json
{ "env": { "MAIL_GUARD": "off" } }
```

It needs `python3` and `git`; without `python3` nothing is checked. It never prints the address. Any other
text shaped like an address counts, also in an `ssh://user@host.tld` URL (`git@` passes) or in a command
chained to the push. A noreply address given inline (`git -c user.email=…`) does not lift the denial.

It guards against accidents and does not see everything: not commits GitHub creates itself, addresses inside
committed files, scripts and aliases that run git, or text the shell reads in (`$(cat f)`). Unpushed commits
by others with their own address are denied too.

## Install

```bash
claude plugin install commit-helper@qte77-claude-code-plugins
```
