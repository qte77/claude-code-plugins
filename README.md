<!-- markdownlint-disable MD033 -->

# qte77-claude-code-plugins

Claude Code plugin marketplace — 29 plugins, 75 skills, 2 agents from production workflows.

Browse the plugin docs at **[qte77.github.io/claude-code-plugins](https://qte77.github.io/claude-code-plugins/)**
(rebuilt from the READMEs on every push to `main`).

**Compatibility:** plugin structure is validated by `make validate` on every pull request,
with the Claude Code version pinned in [`.github/claude-code/package.json`](https://github.com/qte77/claude-code-plugins/blob/main/.github/claude-code/package.json).
That pin is the single tested-against statement; skills carry no per-skill CC version field.

[![License](https://img.shields.io/badge/license-Apache--2.0-blue.svg)](LICENSE)
[![Version](https://img.shields.io/badge/version-4.0.0-blue.svg)](CHANGELOG.md)
[![CodeQL](https://github.com/qte77/claude-code-plugins/actions/workflows/codeql.yaml/badge.svg)](https://github.com/qte77/claude-code-plugins/actions/workflows/codeql.yaml)
[![CodeFactor](https://www.codefactor.io/repository/github/qte77/claude-code-plugins/badge/main)](https://www.codefactor.io/repository/github/qte77/claude-code-plugins/overview/main)

## What

| Plugin | Skills / Agents | Purpose |
| -------- | -------- | --------- |
| **python-dev** | `implementing-python` `testing-python` `reviewing-code` | Python TDD, implementation, code review + uv permissions hook |
| **rust-dev** | `implementing-rust` `testing-rust` `reviewing-rust` | Rust implementation, testing, code review + cargo permissions hook |
| **go-dev** | `implementing-go` `testing-go` `reviewing-go` | Go implementation, testing, code review + go tool permissions hook |
| **typescript-dev** | `implementing-typescript` `testing-typescript` `reviewing-typescript` | TypeScript implementation, testing, code review + npm/vitest permissions hook |
| **cpp-desktop** | `implementing-cpp` `reviewing-cpp` `analyzing-cpp-codebase` | C++ desktop GUI development (wxWidgets, GTK, Qt) |
| **tdd-core** | `testing-tdd` | Language-agnostic TDD methodology (Red-Green-Refactor, AAA) |
| **commit-helper** | `committing-staged-with-message` `creating-pr-from-branch` | Conventional commits + PR creation with approval workflow + private email address hook |
| **codebase-tools** | `researching-codebase` `hardening-codebase` `build-error-resolver` (agent) | Codebase research, 9-phase quality hardening (architecture, docs, 4-agent review), build error resolution |
| **planning** | `triaging-issues` `planner` (agent) | Feature/refactor planning with phased steps, dependencies, risks; GitHub issue triage (ROI × feasibility) |
| **backend-design** | `designing-backend` | System architecture and API design |
| **mas-design** | `designing-mas-plugins` `securing-mas` | Multi-agent plugin design + MAS security (OWASP MAESTRO, MITRE ATLAS, NIST AI RMF, ISO 42001/23894) |
| **security-audit** | `auditing-code-security` `detecting-secrets` `scanning-dependencies` `triaging-security-report` | OWASP Top 10, secrets detection, dependency scanning, report triage |
| **web-recon** | `web-recon` | Authorized web/API attack-surface assessment via [web-recon-kit](https://github.com/qte77/web-recon-kit) (endpoint enum, auth matrix, BOLA/BFLA) |
| **cc-meta** | `synthesizing-cc-bigpicture` `compacting-context` `summarizing-session-end` `distilling-plan-learnings` `handing-off-session` `persisting-bigpicture-learnings` `mining-session-patterns` `cross-checking-research` `go` `done` `wrap` `salvage` | Cross-project synthesis, context compaction, session intelligence |
| **memory-hygiene** | `consolidating-memory` | Scheduled auto-memory clean-up (verify, fix, merge, prune; MEMORY.md as a short index), weekly by default |
| **market-research** | `analyzing-source-project` `researching-industry-landscape` `researching-market` `validating-product-market-fit` `developing-gtm-strategy` `analyzing-contradictions` `synthesizing-research` `generating-slide-deck` | GTM pipeline with teams mode, 2x2 strategy matrix |
| **docs-generator** | `generating-writeup` `generating-tech-spec` `generating-report` | Writeups, tech specs (ADR/RFC), reports with optional pandoc PDF |
| **readme-generator** | `writing-readme` `auditing-readme` | Generate and audit README.md files for repos, accounts, and orgs |
| **website-audit** | `researching-website-design` `auditing-website-usability` `auditing-website-accessibility` `auditing-website-seo-geo` `verifying-design-canvas` | Design research, usability, WCAG 2.2, SEO/GEO audits, design-canvas fidelity checks |
| **design-to-pages** | `syncing-design-snapshot` | Sync a Claude Design page template into a site snapshot and re-apply the repo's own patches (fails on design-side changes) |
| **docs-governance** | `enforcing-doc-hierarchy` `maintaining-agents-md` | Documentation hierarchy audit + agent governance |
| **ralph** | `generating-prd-json-from-prd-md` `generating-interactive-userstory-md` `generating-prd-md-from-userstory-md` | PRD pipeline for the Ralph loop |
| **embedded-dev** | `checking-compliance` `implementing-firmware` `tracing-requirements` `auditing-pcb-design` | CE/FCC compliance, ESP-IDF/PlatformIO, KiCad PCB audit |
| **gha-dev** | `creating-gha` | GitHub Actions creation and Marketplace publishing |
| **sh-dev** | `implementing-shell` `testing-shell` | Bash conventions, ShellCheck, BATS testing |
| **makefile-core** | `creating-makefile` | Makefile scaffolding, linting, and conventions |
| **rag-core** | `implementing-document-indexing` | Heading-boundary chunking, FAISS, PageIndex hybrid retrieval |
| **workspace-setup** | — | Deploys rules, statusline, governance, base settings via SessionStart; copyable `~/.claude` rebuild-persistence snippet |
| **workspace-sandbox** | — | Deploys rules, statusline, sandbox settings via SessionStart |
| **cc-voice** (external) | — | E2E voice — TTS via PTY proxy (/speak), STT via Moonshine (/listen, functional) ([repo](https://github.com/qte77/cc-senses-plugin)) |

Skills activate automatically based on task context.

> **Workspace plugins are mutually exclusive** — install `workspace-setup` (lightweight defaults) **or** `workspace-sandbox` (hardened permissions + bwrap .gitignore), not both. Both use copy-if-not-exists so the first installed wins.

## How

```bash
claude plugin marketplace add qte77/claude-code-plugins
claude plugin install workspace-setup@qte77-claude-code-plugins
claude plugin install python-dev@qte77-claude-code-plugins
```

<details>
<summary><strong>Full setup — all plugins</strong></summary>

```bash
# 1. Add the marketplace
claude plugin marketplace add qte77/claude-code-plugins

# 2. Install all plugins (pick ONE workspace plugin)
claude plugin install python-dev@qte77-claude-code-plugins
claude plugin install rust-dev@qte77-claude-code-plugins
claude plugin install go-dev@qte77-claude-code-plugins
claude plugin install typescript-dev@qte77-claude-code-plugins
claude plugin install cpp-desktop@qte77-claude-code-plugins
claude plugin install tdd-core@qte77-claude-code-plugins
claude plugin install commit-helper@qte77-claude-code-plugins
claude plugin install codebase-tools@qte77-claude-code-plugins
claude plugin install planning@qte77-claude-code-plugins
claude plugin install backend-design@qte77-claude-code-plugins
claude plugin install mas-design@qte77-claude-code-plugins
claude plugin install security-audit@qte77-claude-code-plugins
claude plugin install web-recon@qte77-claude-code-plugins
claude plugin install cc-meta@qte77-claude-code-plugins
claude plugin install memory-hygiene@qte77-claude-code-plugins
claude plugin install market-research@qte77-claude-code-plugins
claude plugin install docs-generator@qte77-claude-code-plugins
claude plugin install readme-generator@qte77-claude-code-plugins
claude plugin install website-audit@qte77-claude-code-plugins
claude plugin install design-to-pages@qte77-claude-code-plugins
claude plugin install docs-governance@qte77-claude-code-plugins
claude plugin install ralph@qte77-claude-code-plugins
claude plugin install embedded-dev@qte77-claude-code-plugins
claude plugin install gha-dev@qte77-claude-code-plugins
claude plugin install sh-dev@qte77-claude-code-plugins
claude plugin install makefile-core@qte77-claude-code-plugins
claude plugin install rag-core@qte77-claude-code-plugins
claude plugin install workspace-setup@qte77-claude-code-plugins    # OR workspace-sandbox

# 3. Verify
claude plugin list
```

</details>

<details>
<summary><strong>Team setup</strong></summary>

Add to `.claude/settings.json` so teammates get marketplace access:

```json
{
  "extraKnownMarketplaces": {
    "qte77-claude-code-plugins": {
      "source": { "source": "github", "repo": "qte77/claude-code-plugins" }
    }
  }
}
```

Each member installs plugins individually with `claude plugin install`.

</details>

<details>
<summary><strong>Manage</strong></summary>

```bash
claude plugin list                                          # List installed
claude plugin install python-dev@qte77-claude-code-plugins    # Install
claude plugin update --all                                  # Update all
claude plugin remove python-dev@qte77-claude-code-plugins     # Remove
```

</details>

<details>
<summary><strong>Development</strong></summary>

```bash
make setup      # Install Claude Code + npm tools
make validate   # Validate plugin structure + JSON syntax
make sync       # Sync .claude/ SoT + the qte77 doc-structure canon into plugin dirs
make check_sync # Verify all copies match SoT (incl. canon template diff-guard)
make lint_md    # Lint markdown files
```

Every plugin must work when installed individually via `claude plugin install`. Shared references (e.g., `python-best-practices.md` in two skills, `workspace-sandbox` duplicating `workspace-setup`'s rules, the canon-derived README template) use real copies kept in sync via `make sync` / `make check_sync`.

</details>

## Why

Most Claude Code plugin collections are grab-bags of one-off commands. These plugins are extracted from real production workflows: each enforces a convention — TDD, OWASP Top 10, the qte77 doc-structure canon, conventional commits — and composes with the others, so a team adopts a coherent SDLC rather than a loose toolbox.

## Refs

- [An Open Agentic Coding Harness](https://qte77.github.io/open-agentic-coding-harness/) — the write-up; these plugins are its plugin layer
- [Claude Code Plugins](https://code.claude.com/docs/en/plugins) — Creating plugins
- [Plugins Reference](https://code.claude.com/docs/en/plugins-reference) — Plugin spec and components
- [Claude Code Memory](https://code.claude.com/docs/en/memory) — Rules and memory management
- [agentskills.io](https://agentskills.io/specification) — SKILL.md frontmatter spec
- [doc-structure canon](https://github.com/qte77/qte77/blob/main/docs/doc-structure.md) — README/doc-structure SoT this marketplace derives from

## License

Apache-2.0 — see [LICENSE](LICENSE).
