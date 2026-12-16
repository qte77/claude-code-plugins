# docs-generator

Academic/technical writeup generation with IEEE citations. PDF export via pandoc optional.

## Skills

- **generating-writeup** — Generates academic/technical writeups with IEEE citations and pandoc PDF output
- **generating-tech-spec** — Generates technical specifications (ADR, RFC, design docs) with structured sections and decision rationale
- **generating-report** — Generates structured reports (project status, analysis, findings) with executive summary and recommendations

## Demo

Try it out after installing:

```text
/generating-writeup quantum computing IEEE
```

This will generate a structured writeup on the given topic with IEEE-style
citations, BibTeX bibliography, and a pandoc command to produce the final PDF.

## Bundled

- **Templates** — `project-report-IMRaD` (scientific/academic) and `technical-doc` (software documentation)
- **Citation styles** — IEEE, APA, Chicago (CSL files in `scripts/writeup/citation-styles/`)
- **Makefile** — `pandoc_run`, `writeup`, `setup_pdf_converter` targets. `writeup` renders the diagrams in
  `docs/arch_vis` through a `plantuml_render` target in your project's Makefile and stops if there is none;
  `SKIP_PUML=1` skips the diagrams
- **SessionStart hook** — warns if pandoc or LaTeX are missing (PDF export only)

## Prerequisites (for PDF export)

Markdown writeups work without any prerequisites. For optional PDF generation:

- [pandoc](https://pandoc.org/installing.html) with citeproc support
- A LaTeX distribution ([TeX Live](https://tug.org/texlive/) or [MiKTeX](https://miktex.org/))

Auto-install with the bundled setup script. If a tool is missing, the plugin prints this command with the
real path when a session starts:

```bash
make -f "<plugin folder>/Makefile" setup_pdf_converter
```

## Future Templates

- `literature-review` — systematic reviews, state-of-the-art surveys
- `design-doc` — engineering design proposals (RFC/ADR style)
- `lab-report` — STEM lab/experiment writeups

## Install

```bash
claude plugin install docs-generator@qte77-claude-code-plugins
```
