# Makefile for claude-code-plugins development.
# Run `make help` to see all available recipes.

.SILENT:
.ONESHELL:
# .ONESHELL runs each recipe as ONE script: without -e only the last line's exit code
# counted, so failing guards (diff -q, test -L || (exit 1)) were silently ignored.
.SHELLFLAGS := -ec
.PHONY: setup setup_claude_code setup_npm_tools validate lint_md test_install sync sync_rules sync_scripts sync_refs sync_canon sync_governance check_sync docs_stage help
.DEFAULT_GOAL := help

# markdownlint-cli2 version used by CI (DavidAnson/markdownlint-cli2-action v23 in the qte77/.github
# lint reusable) and the shared estate config .markdownlint.jsonc must stay a superset of.
MDL_CLI2 := markdownlint-cli2@0.22.0
MDL_SHARED_CONFIG_URL := https://raw.githubusercontent.com/qte77/.github/main/.markdownlint.jsonc


# MARK: setup


setup: setup_claude_code setup_npm_tools  ## Setup plugin dev environment (Claude Code + npm tools)
	# sudo apt-get install -y gh
	echo "Plugin dev environment ready."

setup_claude_code:  ## Install Claude Code CLI
	echo "Installing Claude Code CLI ..."
	curl -fsSL https://claude.ai/install.sh | bash
	echo "Claude Code CLI version: $$(claude --version)"

setup_npm_tools:  ## Install markdownlint-cli2 (pinned to CI's version) for `make lint_md`
	echo "Installing npm dev tools ..."
	npm install -gs $(MDL_CLI2)
	echo "markdownlint-cli2 version: $$(markdownlint-cli2 --version | head -1)"


# MARK: sync


sync: sync_rules sync_scripts sync_refs sync_canon sync_governance  ## Sync .claude/ SoT into plugin dirs

CANON_README_URL := https://raw.githubusercontent.com/qte77/qte77/main/docs/templates/README.template.md
DG_README := plugins/docs-governance/templates/README.md

define DG_README_HEADER
<!-- DERIVED — do not hand-edit. Source of truth:
     https://raw.githubusercontent.com/qte77/qte77/main/docs/templates/README.template.md
     Regenerate with 'make sync'; verify with 'make check_sync'. Tracking: qte77/claude-code-plugins#170 -->
<!-- @sync:begin (content below mirrors the SoT verbatim) -->
endef
export DG_README_HEADER

CANON_CONTRIBUTING_URL := https://raw.githubusercontent.com/qte77/qte77/main/docs/templates/CONTRIBUTING.template.md
DG_CONTRIBUTING := plugins/docs-governance/templates/CONTRIBUTING.md

define DG_CONTRIBUTING_HEADER
<!-- DERIVED — do not hand-edit. Source of truth:
     https://raw.githubusercontent.com/qte77/qte77/main/docs/templates/CONTRIBUTING.template.md
     Regenerate with 'make sync'; verify with 'make check_sync'. Tracking: qte77/claude-code-plugins#170 -->
<!-- @sync:begin (content below mirrors the SoT verbatim) -->
endef
export DG_CONTRIBUTING_HEADER

sync_rules:  ## Sync rules from .claude/rules/ to plugin copies (all consumers use symlinks; this is a no-op kept for the `sync` target wiring)
	@true

sync_scripts:  ## Sync scripts from .claude/scripts/ to plugin copies (all script files use symlinks; this is a no-op kept for the `sync` target wiring)
	@true

sync_refs:  ## Sync shared references within plugins (implementing → reviewing)
	cp plugins/python-dev/skills/implementing-python/references/python-best-practices.md plugins/python-dev/skills/reviewing-code/references/
	cp plugins/rust-dev/skills/implementing-rust/references/rust-best-practices.md plugins/rust-dev/skills/reviewing-rust/references/
	cp plugins/go-dev/skills/implementing-go/references/go-best-practices.md plugins/go-dev/skills/reviewing-go/references/

sync_canon:  ## Regenerate docs-governance README + CONTRIBUTING templates from the qte77 doc-structure canon
	printf '%s\n' "$$DG_README_HEADER" > $(DG_README)
	curl -fsSL $(CANON_README_URL) >> $(DG_README)
	printf '%s\n' "$$DG_CONTRIBUTING_HEADER" > $(DG_CONTRIBUTING)
	curl -fsSL $(CANON_CONTRIBUTING_URL) >> $(DG_CONTRIBUTING)
	echo "Synced $(DG_README) and $(DG_CONTRIBUTING) from the qte77 canon."

sync_governance:  ## Mirror docs-governance templates into the workspace-setup + workspace-sandbox deploy sets
	for p in workspace-setup workspace-sandbox; do
		cp $(DG_README) plugins/$$p/governance/README.md
		cp plugins/docs-governance/templates/CONTRIBUTING.md plugins/$$p/governance/CONTRIBUTING.md
	done

check_sync:  ## Verify all copies are in sync with .claude/ SoT
	@echo "Checking sync..."
	@test -L plugins/workspace-setup/rules/core-principles.md || (echo "ERROR: plugins/workspace-setup/rules/core-principles.md is not a symlink" && exit 1)
	@test -L plugins/workspace-setup/rules/context-management.md || (echo "ERROR: plugins/workspace-setup/rules/context-management.md is not a symlink" && exit 1)
	@test -L plugins/workspace-setup/rules/compound-learning.md || (echo "ERROR: plugins/workspace-setup/rules/compound-learning.md is not a symlink" && exit 1)
	@test -L plugins/workspace-sandbox/rules/core-principles.md || (echo "ERROR: plugins/workspace-sandbox/rules/core-principles.md is not a symlink" && exit 1)
	@test -L plugins/workspace-sandbox/rules/context-management.md || (echo "ERROR: plugins/workspace-sandbox/rules/context-management.md is not a symlink" && exit 1)
	@test -L plugins/workspace-sandbox/rules/compound-learning.md || (echo "ERROR: plugins/workspace-sandbox/rules/compound-learning.md is not a symlink" && exit 1)
	@test -L plugins/workspace-setup/rules/ci-status-checks.md || (echo "ERROR: plugins/workspace-setup/rules/ci-status-checks.md is not a symlink" && exit 1)
	@test -L plugins/workspace-sandbox/rules/ci-status-checks.md || (echo "ERROR: plugins/workspace-sandbox/rules/ci-status-checks.md is not a symlink" && exit 1)
	@test -L plugins/workspace-setup/rules/unattended-execution.md || (echo "ERROR: plugins/workspace-setup/rules/unattended-execution.md is not a symlink" && exit 1)
	@test -L plugins/workspace-sandbox/rules/unattended-execution.md || (echo "ERROR: plugins/workspace-sandbox/rules/unattended-execution.md is not a symlink" && exit 1)
	@test -L plugins/workspace-setup/rules/unattended-execution-ui.md || (echo "ERROR: plugins/workspace-setup/rules/unattended-execution-ui.md is not a symlink" && exit 1)
	@test -L plugins/workspace-sandbox/rules/unattended-execution-ui.md || (echo "ERROR: plugins/workspace-sandbox/rules/unattended-execution-ui.md is not a symlink" && exit 1)
	@test -L plugins/workspace-setup/rules/unattended-execution-arc.md || (echo "ERROR: plugins/workspace-setup/rules/unattended-execution-arc.md is not a symlink" && exit 1)
	@test -L plugins/workspace-sandbox/rules/unattended-execution-arc.md || (echo "ERROR: plugins/workspace-sandbox/rules/unattended-execution-arc.md is not a symlink" && exit 1)
	@test -L plugins/workspace-setup/rules/read-discipline.md || (echo "ERROR: plugins/workspace-setup/rules/read-discipline.md is not a symlink" && exit 1)
	@test -L plugins/workspace-setup/rules/review-tiers.md || (echo "ERROR: plugins/workspace-setup/rules/review-tiers.md is not a symlink" && exit 1)
	@test -L plugins/workspace-setup/rules/agentic-ci.md || (echo "ERROR: plugins/workspace-setup/rules/agentic-ci.md is not a symlink" && exit 1)
	@test -L plugins/workspace-sandbox/rules/read-discipline.md || (echo "ERROR: plugins/workspace-sandbox/rules/read-discipline.md is not a symlink" && exit 1)
	@test -L plugins/workspace-sandbox/rules/review-tiers.md || (echo "ERROR: plugins/workspace-sandbox/rules/review-tiers.md is not a symlink" && exit 1)
	@test -L plugins/workspace-sandbox/rules/agentic-ci.md || (echo "ERROR: plugins/workspace-sandbox/rules/agentic-ci.md is not a symlink" && exit 1)
	@test -L plugins/codebase-tools/skills/researching-codebase/references/core-principles.md || (echo "ERROR: plugins/codebase-tools/skills/researching-codebase/references/core-principles.md is not a symlink" && exit 1)
	@test -L plugins/codebase-tools/skills/researching-codebase/references/context-management.md || (echo "ERROR: plugins/codebase-tools/skills/researching-codebase/references/context-management.md is not a symlink" && exit 1)
	@test -L plugins/cc-meta/skills/compacting-context/references/context-management.md || (echo "ERROR: plugins/cc-meta/skills/compacting-context/references/context-management.md is not a symlink" && exit 1)
	@test -L plugins/workspace-setup/scripts/statusline.sh || (echo "ERROR: plugins/workspace-setup/scripts/statusline.sh is not a symlink" && exit 1)
	@test -L plugins/workspace-sandbox/scripts/statusline.sh || (echo "ERROR: plugins/workspace-sandbox/scripts/statusline.sh is not a symlink" && exit 1)
	@test -L plugins/workspace-setup/scripts/read-once/hook.sh || (echo "ERROR: plugins/workspace-setup/scripts/read-once/hook.sh is not a symlink" && exit 1)
	@test -L plugins/workspace-setup/scripts/read-once/compact.sh || (echo "ERROR: plugins/workspace-setup/scripts/read-once/compact.sh is not a symlink" && exit 1)
	@test -L plugins/workspace-sandbox/scripts/read-once/hook.sh || (echo "ERROR: plugins/workspace-sandbox/scripts/read-once/hook.sh is not a symlink" && exit 1)
	@test -L plugins/workspace-sandbox/scripts/read-once/compact.sh || (echo "ERROR: plugins/workspace-sandbox/scripts/read-once/compact.sh is not a symlink" && exit 1)
	@test -L plugins/workspace-setup/scripts/compact-reminder.sh || (echo "ERROR: plugins/workspace-setup/scripts/compact-reminder.sh is not a symlink" && exit 1)
	@test -L plugins/workspace-sandbox/scripts/compact-reminder.sh || (echo "ERROR: plugins/workspace-sandbox/scripts/compact-reminder.sh is not a symlink" && exit 1)
	@diff -q plugins/python-dev/skills/implementing-python/references/python-best-practices.md plugins/python-dev/skills/reviewing-code/references/python-best-practices.md
	@diff -q plugins/rust-dev/skills/implementing-rust/references/rust-best-practices.md plugins/rust-dev/skills/reviewing-rust/references/rust-best-practices.md
	@diff -q plugins/go-dev/skills/implementing-go/references/go-best-practices.md plugins/go-dev/skills/reviewing-go/references/go-best-practices.md
	@echo "Checking canon + governance sync..."
	@canon=$$(mktemp); curl -fsSL "$(CANON_README_URL)" -o "$$canon"; awk 'f{print} /@sync:begin/{f=1}' "$(DG_README)" | diff -q - "$$canon" || { echo "ERROR: $(DG_README) drifted from the qte77 canon — run 'make sync'"; rm -f "$$canon"; exit 1; }; rm -f "$$canon"
	@canon=$$(mktemp); curl -fsSL "$(CANON_CONTRIBUTING_URL)" -o "$$canon"; awk 'f{print} /@sync:begin/{f=1}' "$(DG_CONTRIBUTING)" | diff -q - "$$canon" || { echo "ERROR: $(DG_CONTRIBUTING) drifted from the qte77 canon — run 'make sync'"; rm -f "$$canon"; exit 1; }; rm -f "$$canon"
	@diff -q "$(DG_README)" plugins/workspace-setup/governance/README.md
	@diff -q plugins/docs-governance/templates/CONTRIBUTING.md plugins/workspace-setup/governance/CONTRIBUTING.md
	@diff -q "$(DG_README)" plugins/workspace-sandbox/governance/README.md
	@diff -q plugins/docs-governance/templates/CONTRIBUTING.md plugins/workspace-sandbox/governance/CONTRIBUTING.md
	@python3 .github/scripts/check-markdownlint-config.py "$(MDL_SHARED_CONFIG_URL)"
	@python3 .github/scripts/check-readme-inventory.py
	@echo "All copies in sync."


# MARK: quality


validate:  ## Validate all plugins (structure + JSON syntax + stable skill hashes)
	echo "Validating plugin structure ..."
	claude plugin validate . --strict  # warnings fail too, such as an unquoted plugin path in a hook
	echo ""
	echo "Checking JSON syntax ..."
	find . -name '*.json' -not -path './.git/*' -not -path '*/node_modules/*' \
		-exec sh -c 'rc=0; for f; do python3 -m json.tool "$$f" > /dev/null || { echo "ERROR: invalid JSON: $$f" >&2; rc=1; }; done; exit $$rc' _ {} +  # with \; find ignores the exit code
	echo "All JSON files valid."
	echo ""
	echo "Checking the content hashes of stable skills ..."
	bash .github/scripts/compute-skill-hashes.sh --check

lint_md:  ## Lint all markdown exactly like CI (FIX=1 to auto-fix)
	npx --yes $(MDL_CLI2) $(if $(FIX),--fix) '*.{md,markdown}'  # .markdownlint-cli2.jsonc adds **/*.md


# MARK: test


test_install:  ## Test marketplace add + install first plugin, then clean up
	MARKETPLACE=$$(python3 -c "import json; print(json.load(open('.claude-plugin/marketplace.json'))['name'])")
	FIRST_PLUGIN=$$(python3 -c "import json; print(json.load(open('.claude-plugin/marketplace.json'))['plugins'][0]['name'])")
	echo "Adding marketplace: $$MARKETPLACE"
	claude plugin marketplace add "$(CURDIR)"
	echo "Installing plugin: $$FIRST_PLUGIN@$$MARKETPLACE"
	claude plugin install "$$FIRST_PLUGIN@$$MARKETPLACE"
	echo "Cleaning up ..."
	claude plugin uninstall "$$FIRST_PLUGIN@$$MARKETPLACE" || true
	claude plugin marketplace remove "$$MARKETPLACE" || true
	echo "Test install succeeded."


# MARK: docs


docs_stage:  ## Stage README/CHANGELOG/LICENSE + plugin READMEs into docs/ for mkdocs
	rm -rf docs/plugins
	mkdir -p docs/plugins
	cp README.md docs/index.md
	cp CHANGELOG.md docs/CHANGELOG.md
	cp LICENSE docs/LICENSE
	for f in plugins/*/README.md; do
		name=$$(basename "$$(dirname "$$f")")
		cp "$$f" "docs/plugins/$$name.md"
	done
	echo "Staged docs into docs/ (gitignored)."


# MARK: help


help:  ## Show available recipes
	@echo "Usage: make [recipe]"
	@echo ""
	@awk '/^# MARK:/ { \
		section = substr($$0, index($$0, ":")+2); \
		printf "\n\033[1m%s\033[0m\n", section \
	} \
	/^[a-zA-Z0-9_-]+:.*?##/ { \
		helpMessage = match($$0, /## (.*)/); \
		if (helpMessage) { \
			recipe = $$1; \
			sub(/:/, "", recipe); \
			printf "  \033[36m%-22s\033[0m %s\n", recipe, substr($$0, RSTART + 3, RLENGTH) \
		} \
	}' $(MAKEFILE_LIST)
