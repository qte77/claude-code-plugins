#!/usr/bin/env bash
# Check optional PDF generation prerequisites on session start
missing=()

command -v pandoc &>/dev/null || missing+=("pandoc")

if ! command -v pdflatex &>/dev/null && ! command -v xelatex &>/dev/null; then
  missing+=("LaTeX (pdflatex or xelatex)")
fi

if [[ ${#missing[@]} -gt 0 ]]; then
  echo "[docs-generator] PDF export unavailable — missing: ${missing[*]}"
  echo "[docs-generator] Markdown writeups will still be generated."
  # %q: the printed command has to work as it is, whatever characters the plugin path holds
  printf '[docs-generator] To enable PDF: make -f %q setup_pdf_converter\n' "$CLAUDE_PLUGIN_ROOT/Makefile"
fi
