# Makefile for Governed Artifacts Research Paper & Archon Automation Pipeline

ifeq ($(OS),Windows_NT)
PYTHON := .venv/Scripts/python.exe
else
PYTHON := .venv/bin/python
endif
PIPELINE := docx2latex_pipeline.py
RESEARCH_PIPELINE := run_research_pipeline.py
DOCX := Governed Artifacts_ A Survey of Lifecycle and Governance Approaches for Prompt and Multimodal Artifacts in Enterprise AI Systems.docx
TEX := governed_artifacts_survey.tex
PDF := governed_artifacts_survey.pdf
IEEE_TEX := governed_artifacts_ieee_twoside.tex
IEEE_PDF := governed_artifacts_ieee_twoside.pdf

.PHONY: all pipeline experiment latex pdf ieee test clean help setup promptsemver-check promptsemver-dataset promptsemver-experiment promptsemver-dataset-hard promptsemver-experiment-hard promptsemver-rq3 promptsemver-pdf promptsemver-test

all: pipeline ieee

## Execute full automated research pipeline: experiment -> update paper -> compile PDF
pipeline:
	$(PYTHON) $(RESEARCH_PIPELINE) --all

## Create the virtualenv and install pinned dependencies (then copy .env.example to .env)
setup:
	python -m venv .venv
	$(PYTHON) -m pip install -r requirements.txt

## PromptSemVer: verify .env (API key, endpoint, model) with one tiny Claude call
promptsemver-check:
	$(PYTHON) -m promptsemver_experimentation.check_api

## PromptSemVer: generate the labelled ticket suite D_eval with Claude (one time; obeys the spend cap)
promptsemver-dataset:
	$(PYTHON) -m promptsemver_experimentation.dataset --generate

## PromptSemVer: run the Baseline -> E1..E4 certification chain and export JSON + LaTeX table
promptsemver-experiment:
	$(PYTHON) $(RESEARCH_PIPELINE) --paper promptsemver --experiment

## PromptSemVer: generate / run the hard ticket set (ambiguous, realistic tickets; higher noise floor)
promptsemver-dataset-hard:
	$(PYTHON) -m promptsemver_experimentation.dataset --generate --variant hard

promptsemver-experiment-hard:
	$(PYTHON) $(RESEARCH_PIPELINE) --paper promptsemver --experiment --dataset hard

## PromptSemVer: RQ3 Monte Carlo study of the power gate (no API calls) -> tables + figures
promptsemver-rq3:
	$(PYTHON) $(RESEARCH_PIPELINE) --paper promptsemver --simulate

## PromptSemVer: compile the manuscript (reads experiment_outputs/ macros, tables and figures/)
promptsemver-pdf:
	cd promptsemver_paper && tectonic -k --keep-logs promptsemver-ieee-peer-review-manuscript.tex

## PromptSemVer: offline unit tests (no API calls)
promptsemver-test:
	$(PYTHON) $(RESEARCH_PIPELINE) --paper promptsemver --test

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
	@echo "  make setup      - Create .venv and install requirements"
	@echo "  make promptsemver-check - Verify .env API key/model with one tiny Claude call"
	@echo "  make promptsemver-dataset - Generate the labelled ticket suite with Claude"
	@echo "  make promptsemver-experiment - Run the Baseline -> E1..E4 chain and export results"
	@echo "  make promptsemver-dataset-hard / promptsemver-experiment-hard - Same, on the hard ticket set"
	@echo "  make promptsemver-rq3 - RQ3 Monte Carlo power-gate study (tables + figures, no API)"
	@echo "  make promptsemver-pdf - Compile the PromptSemVer manuscript with tectonic"
	@echo "  make promptsemver-test - Offline PromptSemVer unit tests"
	@echo "  make pipeline   - Execute full research pipeline: experiment -> write paper -> compile PDF"
	@echo "  make ieee       - Compile IEEE double-sided two-column manuscript ($(IEEE_PDF))"
	@echo "  make experiment - Run Archon testbed on Underwriting Evaluator test case"
	@echo "  make test       - Run unit tests and formal safety invariant verification"
	@echo "  make latex      - Convert the Word (.docx) paper into LaTeX ($(TEX))"
	@echo "  make pdf        - Compile single-column LaTeX into PDF ($(PDF))"
	@echo "  make clean      - Remove auxiliary build files"
