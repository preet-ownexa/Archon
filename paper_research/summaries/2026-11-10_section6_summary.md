# Daily Literature Summary: 2026-11-10 (Day 6)

**Target Paper Section:** Section 6: Architecture, CI/CD Integration & Proof-of-Concept Evaluation  
**Theme:** CI/CD quality gates for ML/LLM systems, Continuous Delivery for Machine Learning (CD4ML), change-aware slice prioritization in regression testing, policy-as-code artifact registries, and empirical simulation analysis of `promptsemver_poc.py`.  
*(Note: Prior daily literature summaries covering Sections 1–5 are archived in [`2026-11-10_section1_summary.md`](file:///Users/chokshi/Documents/Archon/paper_research/summaries/2026-11-10_section1_summary.md) through [`2026-11-10_section5_summary.md`](file:///Users/chokshi/Documents/Archon/paper_research/summaries/2026-11-10_section5_summary.md)).*

---

## 1. Researched Academic Papers

### Paper 1: Machine Learning Operations (MLOps): Overview, Definition, and Architecture
* **Authors:** Dominik Kreuzberger, Niklas Kühl, Sebastian Hirschl
* **Year:** 2023
* **Venue:** *IEEE Access*, Vol. 11, pp. 31866–31879
* **Link / DOI:** [DOI: 10.1109/ACCESS.2023.3262138](https://doi.org/10.1109/ACCESS.2023.3262138) / [arXiv:2205.02302](https://arxiv.org/abs/2205.02302)
* **Key Findings:**
  1. Conducted an extensive systematic literature review, industry tool landscape analysis, and practitioner interview study to construct the definitive, peer-reviewed reference architecture for Machine Learning Operations (MLOps).
  2. Formalized the tripartite artifact lifecycle of modern machine learning applications across three co-dependent axes: **Code**, **Data**, and **Models**, demonstrating why traditional DevOps pipelines designed solely for deterministic compiled code break down when applied to probabilistic AI systems.
  3. Identified **automated model quality gates** and **centralized model registries** as the critical architectural enforcement boundaries separating offline experimental training from production deployment. Without automated quality gates, organizations suffer from severe silent production degradation, manual handoff bottlenecks, and untracked model drift.
  4. Defined the operational pipeline stages of MLOps: Data Engineering, Continuous Training (CT), Model Validation & Quality Gate Verification, Model Packaging & Registry Storage, Continuous Delivery/Deployment (CD), and Continuous Monitoring. Emphasized that every release candidate must be associated with immutable cryptographic provenance linking code commits, training data snapshots, and evaluation metrics.
* **Exact Connection to PromptSemVer:**
  * **Architectural Blueprint for Section 6:** Kreuzberger et al. provide the formal software engineering foundation for PromptSemVer's end-to-end CI/CD pipeline topology. PromptSemVer maps prompts as first-class software artifacts within this tripartite paradigm: prompts represent a hybrid of executable code (logic, control flow, tool declarations) and structured data (templates, few-shot demonstration exemplars).
  * **Grounding for Dual Quality Gates:** PromptSemVer translates Kreuzberger et al.'s abstract "validation gate" into a concrete, two-tier gating architecture: Stage 1 static `PromptABI` contract verification ($\mathcal{O}(1)$ time, zero model inference cost) followed by Stage 2 statistical behavioural certification under a pinned measurement context $\mathcal{M}$.
  * **Provenance and Artifact Registries:** Kreuzberger et al. highlight the necessity of immutable metadata registries. PromptSemVer adopts this by binding every certified version bump to a SHA-256 canonical prompt digest, an evaluation attestation, and a policy-as-code gate in enterprise package managers.

---

### Paper 2: CASPER: Change-Aware Slice Prioritization for Efficient Regression Testing of LLM-based Systems
* **Authors:** Biruk Asmare Muse, Lionel Briand, Yiwei Lu, Keheliya Gallaba
* **Year:** 2026
* **Venue:** *arXiv preprint arXiv:2608.00378* (August 2026)
* **Link / DOI:** [arXiv:2608.00378](https://arxiv.org/abs/2608.00378)
* **Key Findings:**
  1. Formulated and resolved the central dilemma of continuous regression testing in Large Language Model (LLM)-based systems: instance-level testing produces noisy, volatile pass/fail signals due to inherent model stochasticity, while macro-level aggregate metrics mask localized functional regressions across critical application subdomains.
  2. Proposed **CASPER**, an end-to-end testing framework that partitions test suites into semantically coherent and behaviorally consistent **test slices** via an evolutionary search algorithm (`CASPER-SI`), rather than relying on naive semantic clustering.
  3. Developed a **change-aware slice prioritization** mechanism that leverages behavioral signals extracted from execution traces to rank slices by their likelihood of regression following a prompt modification or model update.
  4. Demonstrated empirically across software engineering tasks that prioritizing high-risk test slices dramatically accelerates regression detection, isolates affected behavioral boundaries, and slashes evaluation compute overhead under tight Continuous Integration (CI) execution budgets.
* **Exact Connection to PromptSemVer:**
  * **Validating the CI/CD Economics of PromptSemVer:** Muse et al. rigorously demonstrate that exhaustive regression testing of prompts in CI/CD pipelines is economically and computationally prohibitive if executed naively on every code commit. PromptSemVer directly addresses this operational bottleneck through its layered architecture:
    * **Tier 0 (PromptABI):** Immediate short-circuit evaluation of syntactic/interface breaking changes (such as label renames or parameter deletions) at zero model inference cost, completely bypassing expensive LLM test executions.
    * **Tier 1 (Targeted/Sliced Canary Testing):** Change-aware slice prioritization can be leveraged during pre-merge pull-request checks to detect catastrophic regressions early.
    * **Tier 2 (Statistical Power Gate Certification):** Full statistical certification ($n \ge n_{\text{needed}}$) is triggered only for candidates that survive Tier 0 and Tier 1, ensuring that enterprise test suites spend compute only when statistical rigor is achievable.
  * **Addressing LLM Output Noise in Pipelines:** Muse et al.'s findings regarding the volatility of individual LLM test instances reinforce PromptSemVer's paired non-inferiority framework and replicate noise floor calibration ($p_{\text{floor}}$), proving that single-run or underpowered test suites ($n=100$) are incapable of distinguishing genuine semantic regressions from stochastic sampling jitter.

---

### Paper 3: Continuous Delivery for Machine Learning: Automating the End-to-End Lifecycle of Machine Learning Applications
* **Authors:** Danilo Sato, Arif Wider, Christoph Windheuser
* **Year:** 2019
* **Venue:** *ThoughtWorks White Paper / Martin Fowler Architecture Series*
* **Link / DOI:** [martinfowler.com/articles/cd4ml.html](https://martinfowler.com/articles/cd4ml.html)
* **Key Findings:**
  1. Defined the seminal industry paradigm of **Continuous Delivery for Machine Learning (CD4ML)**, establishing how continuous integration, automated testing, and incremental deployment principles from agile software engineering must be adapted for machine learning applications.
  2. Articulated the principle that ML systems change across three distinct vectors—**Code**, **Data**, and **Models**—requiring automated synchronization, multi-artifact versioning, and auditable lineage.
  3. Outlined the anatomy of an automated CD4ML release pipeline: code commit $\rightarrow$ automated component tests $\rightarrow$ model training / evaluation against holdout datasets $\rightarrow$ threshold-based quality gates $\rightarrow$ model artifact registration $\rightarrow$ canary / shadow production rollout.
  4. Emphasized that reproducibility requires strict version-pinning of dependencies, configuration parameters, and evaluation environments to prevent silent model decay.
* **Exact Connection to PromptSemVer:**
  * **Software Engineering Lineage for PromptOps:** Sato et al. established the conceptual framework for treating non-traditional software assets as versioned dependencies governed by continuous delivery pipelines. PromptSemVer represents the natural evolution of CD4ML into **PromptOps / Promptware Engineering**, establishing formal semantic versioning semantics (`MAJOR.MINOR.PATCH`) where CD4ML historically relied on heuristic metric thresholds.
  * **Integration with Policy-as-Code and Artifact Registries:** PromptSemVer operationalizes CD4ML's automated promotion gate by enforcing cryptographic prompt hashing, static ABI verification, and paired statistical non-inferiority testing as mandatory pre-conditions for promoting prompt artifacts in enterprise registries.

---

## 2. Synthesis & Connection to PromptSemVer PoC Evaluation (`promptsemver_poc.py`)

Section 6 bridges the theoretical formulations established in Section 4 (`PromptABI` and behavioral contracts) and Section 5 (paired non-inferiority statistics and the sample-size power gate) with empirical implementation and DevOps practice.

The proof-of-concept pipeline (`promptsemver_poc.py`) provides an offline, self-contained empirical demonstration of PromptSemVer's dual-contract architecture:
1. **Replicate Discordance Noise Floor Calibration:**
   Running two independent replications of the baseline prompt $v_1$ across 1,000 cases establishes the stochastic noise floor:
   $$p_{\text{disc, floor}} = 0.104$$
   This proves that even identical prompts exhibit $\approx 10.4\%$ pairwise outcome flipping under stochastic decoding ($\sigma_{\varepsilon} = 0.35$), establishing an empirical lower bound for test suite discordance.

2. **Empirical Evaluation of Canonical Prompt Edits (E1–E4):**
   * **Edit E1 (Label Rename: `escalate` $\rightarrow$ `escalation`):**
     * *PromptABI Check:* Fails immediately (`output labels removed/renamed: ['escalate']`).
     * *Computational Cost:* **0 model inference calls ($n=0$)**.
     * *Verdict:* Programmatically rejected as `MAJOR` at commit time.
   * **Edit E2 (Paraphrasing / Rewording, Neutral Quality):**
     * *At $n=100$:* $\hat{d} = +0.020$, 95% Wald CI $[-0.035, +0.075]$, discordance $0.080$, $n_{\text{needed}} = 2041$. Lower bound $-0.035 < -\tau_m = -0.030$. Verdict: `NOT CERTIFIED` (prevents false sense of security).
     * *At $n=3000$:* $\hat{d} = -0.001$, 95% Wald CI $[-0.013, +0.012]$, completely contained within $[-\tau_p, +\tau_p] = [-0.02, +0.02]$. Verdict: Certified as `PATCH`!
   * **Edit E3 (Capability Expansion: Add `billing` Label + Improved Few-Shot Exemplars):**
     * *At $n=100$:* $\hat{d} = +0.020$, 95% Wald CI $[-0.035, +0.075]$, $n_{\text{needed}} = 2041$. Verdict: `NOT CERTIFIED`.
     * *At $n=3000$:* $\hat{d} = +0.038$, 95% Wald CI $[+0.026, +0.050]$. Non-inferior (lower bound $+0.026 > -\tau_m = -0.030$) and significant positive improvement. Verdict: Certified as `MINOR`!
   * **Edit E4 (Regressive Rewording, Latent Quality Reduction):**
     * *At $n=100$:* $\hat{d} = -0.090$, 95% Wald CI $[-0.164, -0.016]$, $n_{\text{needed}} = 2944$. Verdict: `NOT CERTIFIED` (underpowered CI cannot definitively certify regression at 95% confidence).
     * *At $n=3000$:* $\hat{d} = -0.094$, 95% Wald CI $[-0.108, -0.081]$. Upper bound $-0.081 < -\tau_m = -0.030$. Verdict: Certified as `MAJOR` regression!

3. **Power Curve Dynamics:**
   The required sample size formula demonstrates why small test suites ($n=100$) fail:
   $$n \ge \left\lceil \frac{(z_{0.975} + z_{1-\beta})^2 \cdot p_{\text{disc}}}{\tau_p^2} \right\rceil$$
   For $\tau_p = 0.02$ and $1-\beta = 0.80$:
   * $p_{\text{disc}} = 0.05 \implies n \ge 982$
   * $p_{\text{disc}} = 0.10 \implies n \ge 1963$
   * $p_{\text{disc}} = 0.20 \implies n \ge 3925$

This literature review grounds Section 6 in the peer-reviewed principles of MLOps architectures (Kreuzberger et al., 2023), test slice prioritization (Muse et al., 2026), and continuous delivery for machine learning (Sato et al., 2019).
