# docs-generator plugin Makefile
# Usage: make -f "<plugin folder>/Makefile" <target>
.SILENT:
.ONESHELL:
.PHONY: setup_pdf_converter pandoc_run writeup writeup_generate

# Values that hold a file name or other text. Make expands a value from the command line or the
# environment, so a folder named `$(shell ...)` would run as code. Take these as they are written.
# This comes before the first $(shell), which can hand the variables to a process as well.
TEXT_VALUES := INPUT_FILES OUTPUT_FILE TITLE_PAGE TEMPLATE FOOTER_TEXT TOC_TITLE LANGUAGE NUMBER_SECTIONS \
	BIBLIOGRAPHY CSL LIST_OF_FIGURES LIST_OF_TABLES UNNUMBERED_TITLE CONVERTER CC_MODEL SKIP_PUML SKIP_CONTENT \
	WRITEUP_DIR WRITEUP_OUTPUT WRITEUP_BIB WRITEUP_CSL WRITEUP_PUML_DIR WRITEUP_TIMEOUT
# `override` only where the plain assignment had no effect (command line, `make -e`), so that an assignment below
# still beats the environment.
$(foreach v,$(TEXT_VALUES),$(if $(filter command environment,$(firstword $(origin $v))),\
	$(eval $v := $$(value $v))$(if $(filter recursive,$(flavor $v)),$(eval override $v := $$(value $v)))))
# The project's make gets the same values and expands them once more.
MAKEOVERRIDES := $(subst $$,$$$$,$(MAKEOVERRIDES))

# One shell word, whatever characters the text holds. Double quotes are not enough:
# the shell still reads `"`, `$` and backticks in them.
sq = '$(subst ','\'',$(1))'
# Through the shell, because make's own path functions split a path at a space.
PLUGIN_ROOT := $(shell f=$(call sq,$(MAKEFILE_LIST)); cd -- "$$(dirname -- "$${f# }")" && pwd)/

# -- pandoc / writeup --
PANDOC_SCRIPT := $(PLUGIN_ROOT)scripts/writeup/run-pandoc.sh
PDF_CONVERTER_SCRIPT := $(PLUGIN_ROOT)scripts/writeup/setup-pdf-converter.sh
# pandoc_run optional overrides (empty = disabled)
BIBLIOGRAPHY :=
CSL :=
LIST_OF_FIGURES :=
LIST_OF_TABLES :=
UNNUMBERED_TITLE :=
# writeup recipe overrides
WRITEUP_DIR ?= docs/write-up
WRITEUP_OUTPUT ?= $(WRITEUP_DIR)/writeup.pdf
WRITEUP_BIB ?= $(WRITEUP_DIR)/09a_bibliography.bib
WRITEUP_CSL ?= $(PLUGIN_ROOT)scripts/writeup/citation-styles/ieee.csl
WRITEUP_PUML_DIR := docs/arch_vis
SKIP_PUML ?=
SKIP_CONTENT ?= 1
WRITEUP_TIMEOUT ?= 600
# Arguments 3 to 7 of run-pandoc.sh
PANDOC_LAYOUT = $(call sq,$(TITLE_PAGE)) $(call sq,$(TEMPLATE)) $(call sq,$(FOOTER_TEXT)) \
	$(call sq,$(TOC_TITLE)) $(call sq,$(LANGUAGE))

setup_pdf_converter:  ## Setup PDF converter tools. Usage: make setup_pdf_converter CONVERTER=pandoc | For help: make setup_pdf_converter HELP=1
	if [ -n "$(HELP)" ] || [ "$(origin HELP)" = "command line" ]; then
		$(call sq,$(PDF_CONVERTER_SCRIPT)) help
	else
		chmod +x $(call sq,$(PDF_CONVERTER_SCRIPT))
		$(call sq,$(PDF_CONVERTER_SCRIPT)) $(call sq,$(CONVERTER))
	fi

pandoc_run:  ## Convert MD to PDF using pandoc. Usage: dir=docs/en && make pandoc_run INPUT_FILES="$$(printf '%s\036' $$dir/*.md)" OUTPUT_FILE="$$dir/report.pdf" [BIBLIOGRAPHY="$$dir/refs.bib"] [CSL="style.csl"] | Help: make pandoc_run HELP=1
	if [ -n "$(HELP)" ]; then
		$(call sq,$(PANDOC_SCRIPT)) help
	else
		chmod +x $(call sq,$(PANDOC_SCRIPT))
		$(call sq,$(PANDOC_SCRIPT)) $(call sq,$(INPUT_FILES)) $(call sq,$(OUTPUT_FILE)) \
			$(PANDOC_LAYOUT) $(call sq,$(NUMBER_SECTIONS)) \
			$(call sq,$(BIBLIOGRAPHY)) $(call sq,$(CSL)) \
			$(call sq,$(LIST_OF_FIGURES)) $(call sq,$(LIST_OF_TABLES)) $(call sq,$(UNNUMBERED_TITLE))
	fi

# Content generation with CC teams and the /generating-writeup skill, for the two targets below.
define GENERATE_CONTENT
dir=$(call sq,$(WRITEUP_DIR)); limit=$(call sq,$(WRITEUP_TIMEOUT))
echo "=== Generating writeup content (timeout: $${limit}s) ==="
mkdir -p -- "$$dir"
CLAUDE_CODE_EXPERIMENTAL_AGENT_TEAMS=1 \
timeout "$$limit" claude -p \
	"/generating-writeup $$(basename -- "$$dir") IEEE -- Use agent teams for parallel chapter creation. Target: $$dir" \
	--output-format stream-json --verbose \
	$(if $(CC_MODEL),--model $(call sq,$(CC_MODEL))) \
	> "$$dir/generate.jsonl" 2>&1 \
	|| { EXIT_CODE=$$?; [ $$EXIT_CODE -eq 124 ] && echo "Content generation timed out after $${limit}s"; exit $$EXIT_CODE; }
echo "=== Content generation complete. Output: $$dir/generate.jsonl ==="
endef

# Convenience wrapper: content generation + PlantUML regen + pandoc PDF build.
writeup:  ## Build writeup PDF. Usage: make writeup WRITEUP_DIR=docs/write-up/topic [LANGUAGE=de-DE] [SKIP_CONTENT=1] [SKIP_PUML=1]
	puml_dir=$(call sq,$(WRITEUP_PUML_DIR))
	check_diagram_names() {
		for f in "$$puml_dir"/*.plantuml "$$puml_dir"/*.puml; do
			[ -f "$$f" ] || continue
			# The project's recipe puts the name into its own shell text, so quotes here cannot protect it.
			case "$$f" in *[[:cntrl:]\"\$$\`\;\&\|\<\>\\]*)
				printf 'ERROR: rename the diagram %s: its name holds a character that a shell or make reads as code (the generating-writeup skill lists them). SKIP_PUML=1 leaves the diagrams as they are.\n' "$$f" >&2
				exit 1
			esac
		done
	}
	[ -n $(call sq,$(SKIP_PUML)) ] || check_diagram_names
	if [ -z $(call sq,$(SKIP_CONTENT)) ]; then
		echo "=== Generating writeup content with Claude Code teams ==="
		$(GENERATE_CONTENT)
	fi
	if [ -z $(call sq,$(SKIP_PUML)) ]; then
		# Again, because the content step can add diagrams.
		check_diagram_names
		echo "=== Regenerating PlantUML diagrams ==="
		for f in "$$puml_dir"/*.plantuml "$$puml_dir"/*.puml; do
			[ -f "$$f" ] || continue
			echo "  Processing $$f ..."
			$(MAKE) plantuml_render INPUT_FILE="$$f" STYLE="light" OUTPUT_PATH="assets/images" || {
				echo "ERROR: the project's plantuml_render target failed for $$f (SKIP_PUML=1 leaves the diagrams as they are)" >&2
				exit 1
			}
		done
	fi
	echo "=== Building writeup PDF ==="
	dir=$(call sq,$(WRITEUP_DIR)); pdf=$(call sq,$(WRITEUP_OUTPUT))
	chapters=$$(for f in "$$dir"/01_*.md "$$dir"/0[2-8]_*.md "$$dir"/09b_*.md "$$dir"/10_*.md "$$dir"/11_*.md; do [ ! -f "$$f" ] || printf '%s\036' "$$f"; done)
	[ -n "$$chapters" ] || { echo "ERROR: no chapters in $$dir" >&2; exit 1; }
	chmod +x $(call sq,$(PANDOC_SCRIPT))
	$(call sq,$(PANDOC_SCRIPT)) "$$chapters" "$$pdf" $(PANDOC_LAYOUT) true \
		$(call sq,$(WRITEUP_BIB)) $(call sq,$(WRITEUP_CSL)) true false true || exit 1
	echo "=== Writeup PDF: $$pdf ==="

writeup_generate:  ## Generate writeup markdown via CC teams. Usage: make writeup_generate WRITEUP_DIR=docs/write-up/topic [WRITEUP_TIMEOUT=600] [CC_MODEL=sonnet]
	$(GENERATE_CONTENT)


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
	}' $(call sq,$(PLUGIN_ROOT)Makefile)
