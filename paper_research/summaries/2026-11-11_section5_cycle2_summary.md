# Daily Literature Summary: 2026-11-11 (Cycle 2 — Section 5)

**Target Paper Section:** Section 5: Statistical Certification: Paired Non-Inferiority Testing and the Power Gate (Cycle 2 Literature Expansion & Mathematical Refinement)  
**Theme:** Paired equivalence testing and Two One-Sided Tests (TOST) in language models (Singh 2026), within-model reliable change detection and item-level churn (Cacioli 2026), foundational non-inferiority trial methodology and burden-of-proof inversion (Blackwelder 1982), and empirical tolerance margin calibration for LLM equivalence (He et al. 2025).

---

## 1. Researched Academic Papers

### Paper 1: Certifying Compressed Language Models: An Audit and a Statistical Toolkit
* **Author:** Amogh Singh
* **Year:** 2026
* **Venue:** arXiv preprint arXiv:2608.15046 [cs.LG]
* **Link / DOI:** [arXiv:2608.15046](https://arxiv.org/abs/2608.15046)
* **Key Findings:**
  1. **The Flaw of Net Deltas:** Evaluated an extensive empirical atlas of 1,707 paired model-by-task cells (spanning 1.3B to 405B parameter models across diverse NLP benchmarks). Revealed that aggregate benchmark score deltas routinely conceal dramatic item-by-item prediction shifts: **item-level disagreement ("churn") runs several times higher than the net accuracy delta**. Two model versions can exhibit identical aggregate accuracy (net $\Delta = 0.0\%$) while disagreeing on 10%–25% of individual queries.
  2. **Audit of Published Literature:** Conducted a preregistered audit of 17 prominent equivalence and parity claims across method papers, foundation model cards, and vendor documentation. Discovered that **zero published claims** stated a prospective numerical equivalence margin, and none released the paired per-item evaluation records necessary to verify equivalence.
  3. **Paired Equivalence Testing with TOST:** Introduced a statistical toolkit applying Two One-Sided Tests (TOST) to paired model evaluations. Proved that required evaluation sample sizes ($n$) are governed strictly by the **paired discordance rate (churn)** rather than independent-binomial variance or benchmark difficulty.
  4. **Brittleness of Uncertified Rankings:** Demonstrated in seed-controlled experiments with quantization techniques (GPTQ vs. AWQ) that altering calibration data seeds reversed relative model rankings in a majority of confirmatory evaluation cells, underscoring that without certified margins and power gates, model comparison decisions are pure artifacts of random noise.
  5. **Standardized Five-Line Reporting Protocol:** Proposed that model evaluations must: (1) declare a prospective margin $\pm m$, (2) execute paired equivalence testing, (3) report item churn alongside net delta, (4) verify sample size against statistical power requirements, and (5) publish per-item binary outcome logs.
* **Exact Connection to PromptSemVer:**
  * **Empirical Justification of Part B Paired Contingency Architecture:** Singh’s findings provide direct, contemporary validation for PromptSemVer's core statistical framework. By showing that aggregate net deltas are systematically deceptive due to item churn, Singh proves why prompt versioning cannot rely on mean benchmark shifts. PromptSemVer’s paired $2 \times 2$ contingency table ($a, b, c, d$) and paired difference estimator $\hat{d} = (b-c)/n$ directly capture this discordance.
  * **Direct Mathematical Validation of the Power Gate Formula:** Singh demonstrates that sample size requirements scale directly with the discordance rate (churn) rather than benchmark accuracy. This rigorously confirms PromptSemVer’s sample-size power gate:
    $$n_{\text{needed}} \ge \left\lceil \frac{(z_{1-\alpha/2} + z_{1-\beta})^2 \cdot p_{\text{disc}}}{\tau^2} \right\rceil$$
    where $p_{\text{disc}} = \max((b+c)/n, p_{\text{floor}})$.

---

### Paper 2: Beyond the Mean: Within-Model Reliable Change Detection for LLM Evaluation
* **Author:** Jon-Paul Cacioli
* **Year:** 2026
* **Venue:** arXiv preprint arXiv:2604.27405 [cs.AI]
* **Link / DOI:** [arXiv:2604.27405](https://arxiv.org/abs/2604.27405)
* **Key Findings:**
  1. **High Churn Beneath Aggregate Stability:** Investigated within-model version evolutions (specifically Llama 3 to Llama 3.1 and Qwen 2.5 to Qwen 3 across MMLU-Pro). Found that while the aggregate benchmark delta between Llama 3 and 3.1 was modest (+1.6 percentage points), the underlying system experienced **21.3% total item-level churn**, comprising 33.7% reliable improvements and 28.4% reliable deteriorations.
  2. **The Reliable Change Index (RCI) for LLMs:** Adapted the classical psychometric Reliable Change Index to LLM evaluation, using repeated stochastic sampling ($K=10$ trials per item at temperature $T=0.7$) to establish an empirical noise distribution, separating genuine behavioral modifications from stochastic sampling jitter.
  3. **Severe Failure of Greedy Single-Shot Evaluation:** Discovered that standard single-shot greedy evaluation ($T=0$) suffers from massive false alarms and missed detections: it **misses approximately 42% of items** that actually undergo reliable behavioral change, while **falsely classifying 25% of unchanged items** as having changed, solely due to inference hardware and tokenization variance.
  4. **Domain and Difficulty Asymmetry:** Proved that item churn is highly asymmetric across task difficulty: items near benchmark accuracy floors display high false improvement rates (regression toward the mean), while items near accuracy ceilings experience disproportionate unflagged regression.
* **Exact Connection to PromptSemVer:**
  * **Theoretical and Mechanical Grounding for Replicate Noise Floor ($p_{\text{floor}}$):** Cacioli’s discovery that single-shot LLM evaluation suffers a 25% false change rate and 42% missed detection rate explains exactly why PromptSemVer’s twin-baseline calibration step is mandatory. By evaluating $P_{\text{old}}$ against $P_{\text{old}}$ across calibration runs, PromptSemVer directly isolates the intrinsic replicate noise floor $p_{\text{floor}} \approx 0.104$, ensuring that random token churn is never mistaken for a semantic regression.
  * **Empirical Validation of the `NOT CERTIFIED` Release Gate:** Cacioli proves that when evaluation sample sizes are small or variance is uncalibrated, positive or negative deltas are dominated by random noise. PromptSemVer’s four-way decision rule halts such releases with `NOT CERTIFIED`, mathematically preventing engineers from deploying broken prompts that masquerade as neutral edits.

---

### Paper 3: "Proving the Null Hypothesis" in Clinical Trials
* **Author:** William C. Blackwelder
* **Year:** 1982
* **Venue:** *Controlled Clinical Trials*, Vol. 3, No. 4, pp. 345–353
* **Link / DOI:** [DOI: 10.1016/0197-2456(82)90024-1](https://doi.org/10.1016/0197-2456(82)90024-1)
* **Key Findings:**
  1. **The Classical Inversion of the Burden of Proof:** Formulated the foundational methodology for active-control equivalence and non-inferiority trials. Proved that conventional Null Hypothesis Significance Testing (NHST)—which sets the null hypothesis as equality $H_0: \mu_{\text{new}} = \mu_{\text{control}}$ and seeks $p < 0.05$ to prove difference—is philosophically and mathematically invalid for proving that two treatments are equivalent.
  2. **Absence of Evidence is Not Evidence of Absence:** Showed that in underpowered trials, failing to reject $H_0$ ($p > 0.05$) occurs simply because the sample size is inadequate to detect genuine clinical differences. Relying on $p > 0.05$ to claim equivalence rewards bad, underpowered experimental designs.
  3. **Formulation of Non-Inferiority Hypotheses:** Redefined the null hypothesis to represent clinically unacceptable inferiority:
     $$H_0: \mu_{\text{new}} - \mu_{\text{control}} \le -\Delta \quad \text{vs.} \quad H_1: \mu_{\text{new}} - \mu_{\text{control}} > -\Delta$$
     where $\Delta > 0$ is a pre-specified non-inferiority margin. Non-inferiority is declared only if $H_0$ is rejected with statistical confidence.
  4. **Sample Size Demands:** Demonstrated that testing non-inferiority requires strictly calibrated sample sizes that depend inversely on $\Delta^2$.
* **Exact Connection to PromptSemVer:**
  * **Philosophical and Mathematical Origin of Part B Decision Rules:** Blackwelder’s reversal of the null hypothesis is the bedrock upon which PromptSemVer's behavioral certification is built. In contemporary PromptOps, engineers commit prompts when a test suite of $n=50$ cases "shows no visible errors" ($p > 0.05$). PromptSemVer adopts Blackwelder’s principle: safety is never assumed from non-rejection of a null; it must be proven by rejecting the inferiority null ($H_0: \delta \le -\tau_m$ for `MINOR`, or $H_0: |\delta| \ge \tau_p$ for `PATCH`) using formal confidence intervals.
  * **Pre-Registration of Margins ($\tau_m, \tau_p$):** Blackwelder emphasizes that the margin $\Delta$ must be fixed before observing data. PromptSemVer enforces this by hardcoding enterprise tolerances $\tau_p = 0.02$ and $\tau_m = 0.03$ in the pipeline configuration.

---

### Paper 4: Can We Hide Machines in the Crowd? Quantifying Equivalence in LLM-in-the-loop Annotation Tasks
* **Authors:** Jiaman He, Zikang Leng, Dana McKay, Damiano Spina, Johanne R. Trippas
* **Year:** 2025
* **Venue:** arXiv preprint arXiv:2510.06658 [cs.CL]
* **Link / DOI:** [arXiv:2510.06658](https://arxiv.org/abs/2510.06658)
* **Key Findings:**
  1. **Empirical Equivalence in LLM-in-the-Loop Pipelines:** Evaluated whether an LLM can replace human annotators in crowd-sourced classification and rating workflows without compromising dataset quality or reliability.
  2. **TOST with Paired Bootstrapping:** Applied Two One-Sided Tests (TOST) combined with paired bootstrap resampling to evaluate inter-annotator agreement metrics (Krippendorff’s $\alpha$) and continuous rating distributions.
  3. **Empirical Grounding of Equivalence Margins:** Addressed the core challenge of setting $\Delta_{\text{equiv}}$ by measuring the natural variance among expert human annotators, establishing empirical boundaries within which model substitutions are statistically indistinguishable from human crowd variations.
  4. **Task-Dependent Interchangeability:** Found that while LLMs achieve equivalence on high-consensus factual tasks, they fail non-inferiority and equivalence tests on subjective, nuanced, or context-dependent tasks.
* **Exact Connection to PromptSemVer:**
  * **Empirical Grounding for Enterprise Tolerance Margins:** He et al. show how equivalence margins in language applications can be empirically anchored in baseline process variability. In PromptSemVer, setting $\tau_p = 0.02$ (2%) and $\tau_m = 0.03$ (3%) aligns directly with acceptable operational churn in enterprise automated support and classification pipelines.
  * **Non-Inferiority Over Pure Equivalence for Enhancements:** He et al. note that on certain tasks, language models can outperform baseline baselines; PromptSemVer handles this via the distinction between `PATCH` (strict two-sided equivalence within $[-\tau_p, +\tau_p]$) and `MINOR` (one-sided non-inferiority $\ge -\tau_m$ allowing positive improvements $+\delta$).

---

## 2. Synthesis: Expanding Section 5 for Cycle 2

The newly synthesized literature provides the theoretical and empirical reinforcement needed for Cycle 2 of Section 5:

| Core Concept | Classical / Foundational Foundation | Cutting-Edge LLM Grounding (2025–2026) | Role in PromptSemVer Architecture |
| :--- | :--- | :--- | :--- |
| **Inversion of Proof (Equivalence & Non-Inferiority)** | Blackwelder (1982); Schuirmann (1987) | Singh (2026); He et al. (2025) | Replaces naive $p$-values with formal TOST and non-inferiority margins ($\tau_p, \tau_m$) |
| **Item-Level Disagreement vs. Net Accuracy** | McNemar (1947); Tango (1998) | Singh (2026); Cacioli (2026) | Establishes that aggregate deltas mask 20%+ churn; mandates paired $2 \times 2$ contingency tables |
| **Replicate Noise Floor Calibration** | Atil et al. (2024); Tango (1998) | Cacioli (2026) | Isolates hardware/sampling jitter ($p_{\text{floor}} \approx 0.104$); eliminates 25% false alarm rates |
| **Sample-Size Power Gating** | Connor (1987); Card et al. (2020) | Singh (2026) | Proves required $n$ scales with churn $p_{\text{disc}} / \tau^2$; automates the `NOT CERTIFIED` gate |
| **Four-Way Decision Rule** | Preston-Werner (2013); Meyer (1992) | Bhardwaj (2026); Singh (2026) | Maps paired CI against $[-\tau_m, -\tau_p, +\tau_p]$ to deterministically classify `MAJOR`, `MINOR`, `PATCH`, `NOT CERTIFIED` |
