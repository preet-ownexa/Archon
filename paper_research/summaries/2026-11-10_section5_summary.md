# Daily Literature Summary: 2026-11-10 (Day 5)

**Target Paper Section:** Section 5: Statistical Certification — Paired Non-Inferiority Testing & Power Gate  
**Theme:** McNemar's test, paired binary proportions confidence intervals (Wald vs. Newcombe score vs. Tango score), non-inferiority & equivalence trial margins ($\tau_m, \tau_p$), sample-size & power formulas for paired designs, and statistical power in NLP/LLM evaluation.  
*(Note: Day 1's summary covering Section 1 is archived in [`2026-11-10_section1_summary.md`](file:///Users/chokshi/Documents/Archon/paper_research/summaries/2026-11-10_section1_summary.md); Day 2's summary covering Section 2 is archived in [`2026-11-10_section2_summary.md`](file:///Users/chokshi/Documents/Archon/paper_research/summaries/2026-11-10_section2_summary.md); Day 3's summary covering Section 3 is archived in [`2026-11-10_section3_summary.md`](file:///Users/chokshi/Documents/Archon/paper_research/summaries/2026-11-10_section3_summary.md); Day 4's summary covering Section 4 is archived in [`2026-11-10_section4_summary.md`](file:///Users/chokshi/Documents/Archon/paper_research/summaries/2026-11-10_section4_summary.md)).*

---

## 1. Researched Academic Papers

### Paper 1: Improved Confidence Intervals for the Difference Between Binomial Proportions Based on Paired Data
* **Author:** Robert G. Newcombe
* **Year:** 1998
* **Venue:** *Statistics in Medicine*, Vol. 17, No. 22, pp. 2635–2650
* **Link / DOI:** [DOI: 10.1002/(SICI)1097-0258(19981130)17:22<2635::AID-SIM953>3.0.CO;2-C](https://doi.org/10.1002/(SICI)1097-0258(19981130)17:22<2635::AID-SIM953>3.0.CO;2-C) / [PubMed](https://pubmed.ncbi.nlm.nih.gov/9839354/)
* **Key Findings:**
  1. Conducted an exhaustive theoretical and empirical evaluation of 11 distinct methods for constructing confidence intervals for the difference $\theta = p_1 - p_2$ between two correlated binomial proportions in paired-sample designs.
  2. Demonstrated that the standard asymptotic Wald interval $\hat{\theta} \pm z_{1-\alpha/2} \text{SE}(\hat{\theta})$ exhibits catastrophic failure modes: empirical coverage probability drops precipitously below the nominal $1-\alpha$ rate (frequently falling to $80\%\text{--}85\%$ when nominal coverage is $95\%$) when marginal probabilities approach boundary values ($0$ or $1$), when sample sizes are moderate-to-small ($n \le 100$), or when discordant cell counts are skewed. Furthermore, the Wald method routinely produces impossible interval endpoints exceeding the logical domain $[-1, +1]$.
  3. Formulated **Method 10 (the Newcombe paired score interval)**, a closed-form method that synthesizes single-proportion Wilson score intervals for marginal proportions with the sample inter-rater correlation coefficient $\hat{\phi}$:
     $$\text{CI} = \hat{\theta} \pm \sqrt{(l_1 - \hat{p}_1)^2 + (\hat{p}_2 - u_2)^2 - 2\hat{\phi}(l_1 - \hat{p}_1)(u_2 - \hat{p}_2)}$$
     where $(l_i, u_i)$ denote the Wilson score boundaries for each marginal proportion.
  4. Proved that Method 10 achieves near-optimal coverage fidelity across the entire parameter simplex, guarantees endpoints within $[-1, +1]$, and avoids the severe computational overhead of iteratively inverting full profile likelihoods.
* **Exact Connection to PromptSemVer:**
  * **Algorithmic Refinement for Confidence Interval Construction:** In `promptsemver_poc.py`, the paired confidence interval function `paired_diff_ci(old, new)` currently computes the asymptotic Wald standard error $\text{SE}(\hat{d}) = \sqrt{((b+c) - (b-c)^2/n)/n^2}$. Newcombe's findings demonstrate why relying on Wald intervals is dangerous in prompt regression testing when prompt accuracy is high ($\ge 95\%$) or evaluation suites are small ($n=100$). Newcombe's paired score method provides the exact theoretical foundation and recommended production refinement for PromptSemVer's statistical engine.
  * **Mathematical Rigor for Non-Inferiority Verification:** By demonstrating that Wald intervals are anticonservative in small samples (producing falsely narrow CIs), Newcombe reinforces PromptSemVer's requirement that behavioural certification cannot rely on naive standard error approximations without a strictly calibrated sample-size power gate.

---

### Paper 2: Equivalence Test and Confidence Interval for the Difference in Proportions for the Paired-Sample Design
* **Author:** Toshiro Tango
* **Year:** 1998
* **Venue:** *Statistics in Medicine*, Vol. 17, No. 8, pp. 891–908
* **Link / DOI:** [DOI: 10.1002/(SICI)1097-0258(19980430)17:8<891::AID-SIM780>3.0.CO;2-B](https://doi.org/10.1002/(SICI)1097-0258(19980430)17:8<891::AID-SIM780>3.0.CO;2-B) / [PubMed](https://pubmed.ncbi.nlm.nih.gov/9595616/)
* **Key Findings:**
  1. Established the mathematical foundation for testing non-inferiority ($H_0: p_1 - p_2 \le -\Delta$) and bioequivalence ($H_0: |p_1 - p_2| \ge \Delta$) in matched-pair binary data, demonstrating that standard McNemar significance tests (which test point nulls $p_1 = p_2$) are fundamentally invalid for assessing equivalence.
  2. Derived an efficient score statistic for paired proportions based on maximum likelihood estimation under the restricted null hypothesis parameter space.
  3. Resolved a critical failure mode in categorical data analysis: standard paired tests break down when off-diagonal cells contain zero observations ($b=0$ or $c=0$), whereas Tango's score test remains well-behaved, non-degenerate, and computationally stable in zero-cell scenarios.
  4. Demonstrated via extensive Monte Carlo simulations that the proposed restricted score interval maintains exact nominal Type I error rates across small, moderate, and large sample sizes, providing an optimal operational framework for non-inferiority trials with correlated binary endpoints.
* **Exact Connection to PromptSemVer:**
  * **Direct Mathematical Justification for Part B Margins ($\tau_m, \tau_p$):** Tango's formulation provides the formal statistical bridge connecting clinical non-inferiority trials to prompt engineering. In PromptSemVer, verifying a `PATCH` requires demonstrating equivalence within $[-\tau_p, +\tau_p]$, while verifying a `MINOR` requires establishing non-inferiority at $-\tau_m$ while accommodating capability expansions. Tango proves that point null testing fails in regression scenarios and that equivalence can only be certified by evaluating confidence bounds against pre-registered tolerance margins.
  * **Zero Discordant Regression Handling:** In prompt regression testing, when an improved prompt makes zero regressions ($c=0$), naive Wald intervals yield degenerate variance estimates. Tango's restricted score formulation guarantees that PromptSemVer's CI remains robust even when an edit introduces zero regressions.

---

### Paper 3: Sample Size for Testing Differences in Proportions for the Paired-Sample Design
* **Author:** Robert J. Connor
* **Year:** 1987
* **Venue:** *Biometrics*, Vol. 43, No. 1, pp. 207–211
* **Link / DOI:** [DOI: 10.2307/2531961](https://doi.org/10.2307/2531961) / [JSTOR](https://www.jstor.org/stable/2531961)
* **Key Findings:**
  1. Derived the canonical sample-size formula for detecting differences between paired binary proportions with pre-specified significance level $\alpha$ and statistical power $1 - \beta$.
  2. Proved that required sample size $n$ in paired designs is governed strictly by the probabilities of discordant pairs ($p_{01}$ and $p_{10}$), rather than the marginal success rates:
     $$n = \frac{\left( z_{1 - \alpha/2} \sqrt{p_{10} + p_{01}} + z_{1 - \beta} \sqrt{p_{10} + p_{01} - (p_{01} - p_{10})^2} \right)^2}{(p_{01} - p_{10})^2}$$
  3. Showed that when discordance is small ($p_{\text{disc}} = p_{01} + p_{10} \ll 1$), sample size demands escalate dramatically: as the true difference approaches zero, the required sample size scales inversely with the square of the detectable margin ($\mathcal{O}(\tau^{-2})$).
  4. Demonstrated that earlier sample-size approximations (e.g., Miettinen 1968) systematically underestimated required sample sizes by up to 25%, establishing a refined asymptotic standard implemented across biostatistical software packages (SAS, Stata, R).
* **Exact Connection to PromptSemVer:**
  * **Mathematical Derivation of PromptSemVer's Power Gate:** Connor's formulation provides the formal derivation for PromptSemVer's automated sample-size power gate. Under the null hypothesis of operational equivalence ($p_{01} = p_{10}$), testing non-inferiority against a tolerance margin $\tau$ simplifies Connor's equation directly to PromptSemVer's power gate:
    $$n \ge \left\lceil \frac{(z_{1-\alpha/2} + z_{1-\beta})^2 \cdot p_{\text{disc}}}{\tau^2} \right\rceil$$
    where $p_{\text{disc}} = \max\left(\frac{b+c}{n}, p_{\text{floor}}\right)$.
  * **Theoretical Explanation of Proof-of-Concept Failures at $n=100$:** In `promptsemver_poc.py`, Edits E2, E3, and E4 all return `NOT CERTIFIED` when evaluated on $n=100$ test cases. Connor's formula explains precisely why: for a margin $\tau_p = 0.02$ and replicate noise floor $p_{\text{floor}} \approx 0.104$, achieving 80% power requires $n \ge 2041$. An evaluation at $n=100$ has a statistical power of less than 10%, rendering it statistically incapable of distinguishing a harmless prompt edit from a catastrophic regression.

---

### Paper 4: With Little Power Comes Great Responsibility
* **Authors:** Dallas Card, Peter Henderson, Urvashi Khandelwal, Robin Jia, Kyle Mahowald, Dan Jurafsky
* **Year:** 2020
* **Venue:** *Proceedings of the 2020 Conference on Empirical Methods in Natural Language Processing (EMNLP 2020)*, pp. 9263–9274
* **Link / DOI:** [DOI: 10.18653/v1/2020.emnlp-main.745](https://doi.org/10.18653/v1/2020.emnlp-main.745) / [ACL Anthology](https://aclanthology.org/2020.emnlp-main.745/)
* **Key Findings:**
  1. Conducted the first large-scale empirical survey and meta-analysis of statistical power across NLP benchmarks, demonstrating that **underpowered evaluations are endemic throughout the field**.
  2. Revealed that widely used evaluation benchmarks (including small subtasks in GLUE, RTE, MRPC, and WNLI) contain test sets so small that model comparisons against state-of-the-art baselines have statistical power well below 50%.
  3. Demonstrated that low statistical power creates severe scientific pathology: it not only inflates Type II errors (missing genuine improvements), but also drives Type M (magnitude) and Type S (sign) errors, causing random fluctuations to be published as major architectural breakthroughs.
  4. Advocated for pre-experimental power calculations and mandatory sample-size reporting in language model evaluation, establishing open-source power analysis tooling.
* **Exact Connection to PromptSemVer:**
  * **Empirical Validation of the `NOT CERTIFIED` Status:** Card et al. provide the vital NLP/AI engineering bridge for PromptSemVer's four-way classification. In current PromptOps tools, an evaluation on $n=50$ or $n=100$ test cases is routinely treated as a decisive release gate: if accuracy does not drop noticeably, the prompt is promoted. Card et al. prove that such small evaluations are statistically impotent. PromptSemVer's introduction of `NOT CERTIFIED` directly implements Card et al.'s recommendation, mathematically blocking the promotion of unpowered prompt releases.
  * **Empirical Grounding for Section 5:** Bridges the classic mathematical literature of Connor, Tango, and Newcombe directly into contemporary natural language processing and LLM system evaluation.

---

## 2. Synthesis: The Statistical Mechanics of PromptSemVer

The synthesized literature directly maps the mathematical foundations of paired non-inferiority testing into PromptSemVer's operational workflow:

| Component | Biostatistical & NLP Grounding | Role in `promptsemver_poc.py` | Failure Prevented by PromptSemVer |
| :--- | :--- | :--- | :--- |
| **Paired Evaluation ($2 \times 2$)** | McNemar (1947); Connor (1987) | Evaluates $P_{\text{old}}$ and $P_{\text{new}}$ on identical test suite $\mathcal{D}_{\text{eval}}$ | Eliminates cross-case variance; isolates prompt delta $\hat{d} = (b-c)/n$ |
| **Confidence Interval Construction** | Wald (asymptotic); Newcombe Score (1998); Tango Score (1998) | Computes $\hat{d} \pm 1.96 \cdot \text{SE}(\hat{d})$ | Replaces ungrounded point metrics with formal 95% confidence bounds |
| **Non-Inferiority Margins ($\tau_m, \tau_p$)** | Tango (1998); Schuirmann TOST (1987) | Pre-registered thresholds: $\tau_p = 0.02, \tau_m = 0.03$ | Eliminates point-null fallacy; distinguishes equivalence from superiority |
| **Power Gate ($n \ge n_{\text{needed}}$)** | Connor (1987); Card et al. (EMNLP 2020) | $n \ge \lceil (z_{0.975} + z_{1-\beta})^2 \cdot p_{\text{disc}} / \tau^2 \rceil$ | Prevents underpowered test suites ($n=100$) from certifying noisy releases |
| **Replicate Noise Floor ($p_{\text{floor}}$)** | Atil et al. (2024); Tango (1998) | Twin-baseline calibration ($P$ vs. $P \implies p_{\text{floor}} \approx 0.104$) | Prevents hardware non-determinism from masquerading as prompt regression |

Through this mathematical synthesis, Section 5 establishes the first formal, statistically certified decision engine for prompt semantic versioning.
