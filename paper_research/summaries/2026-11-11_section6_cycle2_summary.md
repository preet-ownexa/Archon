# Daily Literature Summary: 2026-11-11 (Cycle 2 — Section 6)

**Target Paper Section:** Section 6: Architecture, CI/CD Integration, and Proof-of-Concept Evaluation (Cycle 2 Literature Expansion & Empirical Refinement)  
**Theme:** Deployer-side LLM supply chain governance, production contracts and compatibility gates (Chishti et al. 2026), automated self-testing as an evidence-driven CI/CD quality gate (Maiorano 2026), and longitudinal continuous integration maintenance dynamics (Chen et al. 2026).

---

## 1. Researched Academic Papers

### Paper 1: Test Before You Deploy: Governing Updates in the LLM Supply Chain
* **Authors:** Mohd Sameen Chishti, Damilare Peter Oyinloye, Jingyue Li (Norwegian University of Science and Technology - NTNU)
* **Year:** 2026
* **Venue:** arXiv preprint arXiv:2604.27789 [cs.SE]
* **Link / DOI:** [arXiv:2604.27789](https://arxiv.org/abs/2604.27789)
* **Key Findings:**
  1. **The Vulnerability of Silent Provider-Side Updates:** Examines the growing fragility of software systems relying on third-party foundation models. Hosted LLM providers (e.g., OpenAI, Anthropic, Google) frequently and silently update model checkpoints, RLHF alignments, and serving infrastructure behind fixed API endpoints without updating semantic versions or issuing fine-grained release notes.
  2. **The Hazard of "Negative Flips":** Demonstrates that vendor-reported improvements on broad, aggregate public benchmarks (e.g., MMLU, GSM8K) systematically mask localized degradations—referred to as **negative flips**—where an upgraded model version fails queries, formatting rules, or edge cases that the previous checkpoint handled reliably.
  3. **Deployer-Side Governance Framework:** Concludes that application reliability cannot rely on vendor trust; control must shift to deployer-controlled validation pipelines. Proposes a three-pillar framework:
     * *Production Contracts:* Explicit, machine-readable specifications of acceptable model behavior, structured output constraints, and task-specific performance thresholds.
     * *Risk-Category-Based Testing Suites:* Stratified test suites segmenting evaluation into high-risk functional domains: structured formatting compliance (e.g., 100% JSON schema adherence), domain-specific logic execution (e.g., SQL query execution pass rates), and security/safety guardrail compliance.
     * *Compatibility Gates:* Automated CI/CD checkpoints that compare new model snapshots against production contracts, blocking deployment and triggering alerts or fallbacks whenever regressions breach tolerance thresholds.
* **Exact Connection to PromptSemVer:**
  * **Architectural Grounding of PromptSemVer's Quality Gates:** Chishti et al.'s deployer-side governance paradigm provides the exact systems-level motivation for Section 6. In PromptSemVer, the developer acts as the deployer who cannot trust vendor promises or unpinned endpoints.
  * **Dual Contract Alignment:** Chishti et al.'s "Production Contracts" directly parallel PromptSemVer's **Part A (`PromptABI`)** (which enforces strict syntactic schema constraints with zero model invocations) and **Part B (Behavioural Contract)** (which enforces non-inferiority thresholds).
  * **Empirical Reinforcement of Stage 1 & Stage 2 CI/CD Gates:** PromptSemVer operationalizes Chishti et al.'s compatibility gates by embedding them into a formal two-stage CI/CD pipeline, where Stage 1 terminates ABI-incompatible updates in $\mathcal{O}(1)$ time without API expenditure, and Stage 2 subjects candidate prompts to paired non-inferiority evaluation under a pinned measurement context.

---

### Paper 2: Automated Self-Testing as a Quality Gate: Evidence-Driven Release Management for LLM Applications
* **Author:** Alexandre Cristovão Maiorano
* **Year:** 2026
* **Venue:** arXiv preprint arXiv:2603.15676 [cs.SE]
* **Link / DOI:** [arXiv:2603.15676](https://arxiv.org/abs/2603.15676)
* **Key Findings:**
  1. **Inadequacy of Traditional CI/CD for AI Systems:** Observes that traditional CI/CD pipelines fail when applied to LLM-driven applications because generative model outputs are inherently stochastic and variable, rendering deterministic string-assertion unit tests brittle or useless.
  2. **Evidence-Driven Quality Gate Architecture:** Introduces an automated self-testing framework that acts as a continuous quality gate across the software release lifecycle. Rather than relying on sporadic, qualitative human reviews, the framework executes automated test suites spanning five critical dimensions:
     * *Task Success Rate* (domain correctness);
     * *Research Context Preservation* (retrieval and conversational memory);
     * *P95 Latency* (operational execution overhead);
     * *Safety Pass Rate* (guardrail adherence);
     * *Evidence Coverage* (substantiation of generated claims, identified as the most sensitive discriminator for regressions).
  3. **Operational Decision Triage:** The quality gate evaluates pipeline test telemetry to issue clear, auditable release actions: **`PROMOTE`** (safe for production release), **`HOLD`** (inconclusive evidence or minor variance requiring review), or **`ROLLBACK`** (confirmed functional or safety regression).
  4. **Longitudinal Case Study Validation:** Evaluated over 38 comprehensive evaluation runs spanning 20+ release iterations of an enterprise multi-agent conversational AI system in an active staging environment, proving that automated quality gates successfully intercept catastrophic regressions (`ROLLBACK` builds) that escape ad-hoc developer inspection.
  5. **Limits of Uncalibrated Scoring:** Notes that naive aggregate metric comparisons without statistical confidence intervals suffer from release instability, occasionally flagging benign stochastic noise as regressions or passing underpowered canary tests.
* **Exact Connection to PromptSemVer:**
  * **Mathematical Formalization of Release Actions:** Maiorano’s operational triage (`PROMOTE`, `HOLD`, `ROLLBACK`) directly corresponds to PromptSemVer’s four-way certification calculus:
    * $\text{Maiorano's } \texttt{PROMOTE} \iff \text{PromptSemVer's } \texttt{PATCH} \text{ or } \texttt{MINOR}$;
    * $\text{Maiorano's } \texttt{HOLD} \iff \text{PromptSemVer's } \texttt{NOT CERTIFIED}$;
    * $\text{Maiorano's } \texttt{ROLLBACK} \iff \text{PromptSemVer's } \texttt{MAJOR}$.
  * **Providing the Missing Statistical Foundation:** Maiorano identifies gate instability as a key vulnerability in LLM CI/CD. PromptSemVer solves this open challenge by providing the exact mathematical apparatus Maiorano’s framework lacks: paired non-inferiority confidence intervals ($\hat{d} = (b-c)/n$), replicate noise floor calibration ($p_{\text{disc, floor}}$), and sample-size power gating ($n \ge n_{\text{needed}}$). This ensures that a build is placed on `HOLD` (`NOT CERTIFIED`) precisely when the evaluation suite lacks sufficient power to certify equivalence.

---

### Paper 3: SWE-CI: Evaluating Agent Capabilities in Maintaining Codebases via Continuous Integration
* **Authors:** Jialong Chen, Xander Xu, Hu Wei, Chuan Chen, Bing Zhao
* **Year:** 2026
* **Venue:** arXiv preprint arXiv:2603.03823 [cs.SE]
* **Link / DOI:** [arXiv:2603.03823](https://arxiv.org/abs/2603.03823)
* **Key Findings:**
  1. **From Static Snapshots to Longitudinal CI Evolution:** Highlights that existing benchmarks (e.g., SWE-bench) evaluate LLMs on isolated, one-shot bug fixes. Introduces **SWE-CI**, a benchmark assessing code maintenance across real-world continuous integration cycles (100 repository tasks, averaging 71 consecutive commits and 233 days of development history).
  2. **Severe Regression Drift Across Commits:** Uncovers that contemporary language models experience severe performance degradation when maintaining codebases across multi-round continuous integration workflows. While an agent may pass a localized unit test on commit $k$, unmonitored side effects cause compound regression failures by commit $k+5$.
  3. **The Necessity of Cumulative CI Governance:** Concludes that long-term code and prompt maintenance requires continuous regression monitoring, automated test selection, and strict version control gates to prevent longitudinal decay.
* **Exact Connection to PromptSemVer:**
  * **Longitudinal Prompt Governance:** Chen et al.’s findings confirm that prompt maintenance cannot be treated as isolated, ephemeral edits. Without strict semantic contracts, prompt changes accumulate silent behavioral debt across releases.
  * **Cryptographic Attestation and Provenance:** PromptSemVer addresses the multi-commit degradation observed in SWE-CI by generating immutable provenance attestations (binding $\langle h_{\mathcal{P}_{\text{old}}}, h_{\mathcal{P}_{\text{new}}}, \mathcal{M}, \hat{d}, \text{CI}_{95}, n, v_{\text{cert}} \rangle$) deposited into an artifact registry, establishing an unbroken cryptographic chain of behavioral certification across the entire release lifecycle.

---

## 2. Synthesis: Deepening Section 6 for Cycle 2

The integration of Chishti et al. (2026), Maiorano (2026), and Chen et al. (2026) enriches Section 6 by providing state-of-the-art 2026 software engineering context:

| Architectural Component in Section 6 | Conventional CI/CD & MLOps Precedent | Cutting-Edge LLM CI/CD Grounding (2026) | Role in PromptSemVer Realization |
| :--- | :--- | :--- | :--- |
| **Deployer-Side Quality Gate** | Sato et al. (2019) CD4ML; Kreuzberger et al. (2023) | Chishti et al. (2026) [arXiv:2604.27789] | Shifts authority from opaque provider claims to local CI/CD compatibility gates governed by `PromptABI` |
| **Evidence-Driven Multi-Tier Gating** | Muse et al. (2026) CASPER; OPA / Rego | Maiorano (2026) [arXiv:2603.15676] | Maps `PROMOTE` / `HOLD` / `ROLLBACK` to `PATCH` / `MINOR` / `NOT CERTIFIED` / `MAJOR`, preventing ungrounded merges |
| **Longitudinal Maintenance & Provenance** | in-toto / SLSA Specifications | Chen et al. (2026) SWE-CI [arXiv:2603.03823] | Prevents compound multi-commit regression drift through cryptographically signed attestation manifests in artifact registries |
| **Execution Economics & Prefix Caching** | Zheng et al. (2024) SGLang; vLLM | Muse et al. (2026); Chishti et al. (2026) | Combines Tier 0 static checks ($0.00$), Tier 1 risk-stratified canaries ($n=100$), and Tier 2 batched prefix-cached certification ($n=3000$) |
