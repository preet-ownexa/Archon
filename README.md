# PromptSemVer & Archon — Governed Promptware Artifacts

Research code, evaluation suites, cached model predictions, Monte Carlo simulations, and LaTeX manuscripts for **PromptSemVer** and **Archon**.

---

## PromptSemVer: Decidable Interface Contracts and Statistically Certified Behavioural Semantic Versioning for Prompts in Enterprise AI Systems

**Authors:** Preetkumar Chokshi, Shivam Patel  
**Manuscript:** [`promptsemver_paper/promptsemver-ieee-peer-review-manuscript.tex`](promptsemver_paper/promptsemver-ieee-peer-review-manuscript.tex) ([compiled PDF](promptsemver_paper/promptsemver-ieee-peer-review-manuscript.pdf))

### Overview

PromptSemVer decomposes prompt compatibility into a dual-contract architecture:

1. **Part A — PromptABI (`promptsemver_experimentation/abi.py`):** A decidable static interface contract $\mathcal{A} = \langle \mathcal{I}, \mathcal{O}, \mathcal{T}_{\text{tools}}, \mathcal{C}_{\text{model}} \rangle$ governing input parameters (contravariant), output label sets and flat structural JSON schemas (covariant), callable tool manifests, and execution constraints. Verified at commit time in linear time $\mathcal{O}(|\mathcal{I}| + |\mathcal{O}| + |\mathcal{T}_{\text{tools}}|)$ with zero model calls.
2. **Part B — Statistical Behavioural Contract (`promptsemver_experimentation/stats.py`):** A model-relative paired non-inferiority hypothesis testing framework evaluated under a pinned measurement context $\mathcal{M} = \langle \text{model}, \text{params}, \mathcal{D}_{\text{eval}}, \pi_{\text{seed}} \rangle$, featuring:
   - Replicate discordance noise floor ($p_{\text{floor}}$) calibration;
   - Two-sided sample-size power gate ($n_{\text{needed}} = \lceil (z_{1-\alpha/2} + z_{1-\beta/2})^2 \cdot p_{\text{eff}} / \tau_p^2 \rceil$ with 10%–40% headroom recommended for same-sample $p_{\text{eff}}$ estimation);
   - Newcombe hybrid score interval fallback when $b + c < 20$;
   - Total four-way semantic verdict: `MAJOR`, `PATCH`, `MINOR`, or `NOT CERTIFIED`.

### Key Empirical & Simulation Results

- **Production Model Evaluation (`claude-haiku-5-5`, effort `low`, 3,000 tickets, 15,000 batch calls, \$0.57):**
  - Baseline replicate noise floor: $p_{\text{floor}} = 0.0023$ (0.23%, A/A control certifies `PATCH`).
  - **E1 (label rename `escalate -> escalation`):** Rejected at Tier 0 in $2.9\,\mu\text{s}$ with 0 model calls (`MAJOR`).
  - **E2 (cosmetic rewording):** `NOT CERTIFIED` at $n = 100$ (Newcombe CI $[-0.037, +0.037]$), certified `PATCH` at $n = 3{,}000$ ($\hat{d} = -0.001$, CI $[-0.004, +0.002]$, $n_{\text{needed}} = 141$).
  - **E3 (add `billing` label):** `NOT CERTIFIED` at $n = 100$, certified `MINOR` at $n = 3{,}000$ ($\hat{d} = +0.000$, CI $[-0.003, +0.003]$ under 4-label vs. fallback scoring).
  - **E4 (regressive cleanup dropping billing routing):** `NOT CERTIFIED` at $n = 100$, certified `MAJOR` at $n = 3{,}000$ ($\hat{d} = -0.090$, CI $[-0.101, -0.079]$, 279 regressions vs. 9 gains).
- **RQ3 Monte Carlo Study (`promptsemver_experimentation/simulation.py`, 585 cells):**
  - Under simulated noise ($p_{\text{disc}} = 0.10$, $\delta = -2\tau_m$, $\tau_m = 0.03$) at $n = 100$, shipping on point estimates releases 20.9% of genuine 6-point regressions, whereas PromptSemVer releases 0.0%.

### Repository Structure

```text
promptsemver_experimentation/
  abi.py                 # Part A: PromptABI static subtyping checker
  stats.py               # Part B: McNemar/Newcombe CIs, power gate, 4-way certifier
  dataset.py             # Fingerprinted ticket suite generator & fallback scoring
  runner.py              # Anthropic Message Batches & sync runner with twin-run cache
  chain.py               # End-to-end Baseline -> E1..E4 evaluation & LaTeX table export
  simulation.py          # RQ3 Monte Carlo study (585 cells, 4 policies)
  config.py              # Settings & model pricing configuration (.env)
  data/                  # Fingerprinted 3,000-ticket suite (tickets.jsonl + metadata)
  prompts/               # Baseline & E1..E4 YAML prompt artifacts

promptsemver_paper/
  promptsemver-ieee-peer-review-manuscript.tex
  promptsemver-ieee-peer-review-manuscript.pdf
  experiment_outputs/
    chain_results.json   # Full measured E1..E4 results & token/cost accounting
    predictions/         # Cached raw predictions (15,000 calls)
    rq3/                 # RQ3 Monte Carlo outputs & generated LaTeX tables
  figures/               # Manuscript figures
```

### Reproducing PromptSemVer Results

```bash
# Install dependencies
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt

# Re-run unit tests (Part A, Part B, and RQ3 simulation checks)
python -m unittest tests/test_promptsemver.py

# Re-run RQ3 Monte Carlo simulation (no API key needed)
python run_research_pipeline.py --paper promptsemver --simulate

# Re-run Baseline -> E1..E4 certification from cached predictions (no API calls)
# (Copy .env.example to .env first; cached predictions are in experiment_outputs/predictions/)
python run_research_pipeline.py --paper promptsemver --experiment

# Dry-run cost estimate
python run_research_pipeline.py --paper promptsemver --dry-run
```

---

## Archon: Reference Architecture for Promptware Governance

This repository also contains the **Archon** manuscript and testbed (`Archon-Revised-v4.tex`, `archon_experimentation/`, `pipeline/`, `policies/`, `manifests/`).

```bash
python run_research_pipeline.py --all
```
