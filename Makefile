# Makefile for Governed Artifacts Research Paper & Archon Automation Pipeline

PYTHON := .venv/bin/python
PIPELINE := docx2latex_pipeline.py
RESEARCH_PIPELINE := run_research_pipeline.py
DOCX := Governed Artifacts_ A Survey of Lifecycle and Governance Approaches for Prompt and Multimodal Artifacts in Enterprise AI Systems.docx
TEX := governed_artifacts_survey.tex
PDF := governed_artifacts_survey.pdf
IEEE_TEX := governed_artifacts_ieee_twoside.tex
IEEE_PDF := governed_artifacts_ieee_twoside.pdf

.PHONY: all pipeline experiment latex pdf ieee test clean help

all: pipeline ieee

## Execute full automated research pipeline: experiment -> update paper -> compile PDF
pipeline:
	$(PYTHON) $(RESEARCH_PIPELINE) --all

## Compile IEEE double-sided two-column publication manuscript
ieee:
	tectonic -k --keep-logs --synctex $(IEEE_TEX)

## Run only the Archon experimentation testbed and export empirical tables
experiment:
	$(PYTHON) $(RESEARCH_PIPELINE) --experiment

## Run test suite for experimentation engine, invariants, and pipeline
test:
	$(PYTHON) $(RESEARCH_PIPELINE) --test

## Convert Word (.docx) to LaTeX (.tex)
latex:
	$(PYTHON) $(PIPELINE) -i "$(DOCX)" -o "$(TEX)"

## Convert Word (.docx) to LaTeX (.tex) and compile to PDF (.pdf)
pdf:
	$(PYTHON) $(PIPELINE) -i "$(DOCX)" -o "$(TEX)" --pdf

## Clean ephemeral TeX compiler lock files (preserves shared .aux/.log/.out/.synctex for co-writers)
clean:
	rm -f *.fls *.fdb_latexmk *.xdv

help:
	@echo "Available targets:"
	@echo "  make pipeline   - Execute full research pipeline: experiment -> write paper -> compile PDF"
	@echo "  make ieee       - Compile IEEE double-sided two-column manuscript ($(IEEE_PDF))"
	@echo "  make experiment - Run Archon testbed on Underwriting Evaluator test case"
	@echo "  make test       - Run unit tests and formal safety invariant verification"
	@echo "  make latex      - Convert the Word (.docx) paper into LaTeX ($(TEX))"
	@echo "  make pdf        - Compile single-column LaTeX into PDF ($(PDF))"
	@echo "  make clean      - Remove auxiliary build files"
