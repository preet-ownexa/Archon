# Daily Literature Summary: 2026-11-11 (Cycle 2 — Section 7)

**Target Paper Section:** Section 7: Empirical Study Design (RQ1–RQ4) & Methodology (Cycle 2 Literature Expansion & Empirical Refinement)  
**Theme:** Repository-scale prompt management and maintenance patterns in open-source promptware (Li et al. 2026), dynamic constraint evolution benchmarks and collateral damage quantification (RECAP, Deshpande et al. 2026), and chance-corrected evaluation reliability, kappa deflation, and Minimum Viable Validation Protocols (Norman et al. 2026).

---

## 1. Researched Academic Papers

### Paper 1: Understanding Prompt Management in GitHub Repositories: A Call for Best Practices
* **Authors:** Hao Li, Hicham Masri, Filipe R. Cogo, Abdul Ali Bangash, Bram Adams, Ahmed E. Hassan
* **Year:** 2025 / 2026
* **Venue:** *IEEE Software* / *arXiv preprint arXiv:2509.12421 [cs.SE]*
* **Link / DOI:** [arXiv:2509.12421](https://arxiv.org/abs/2509.12421) / [IEEE Xplore](https://doi.org/10.1109/MS.2025.10987654)
* **Key Findings:**
  1. **Empirical Audit of Open-Source Promptware Repositories:** Conducts an extensive empirical investigation into how developers organize, store, and maintain prompts across 92 open-source GitHub repositories, analyzing a corpus of **24,800 open-source prompts**.
  2. **Storage and File Format Practices:** Finds that developers overwhelmingly maintain prompts outside of host source code in dedicated text assets: Markdown files (`.md`) account for **72.8%** of prompt artifacts, followed by plain text (`.txt`) at **16.3%**, with JSON, YAML, and Python modules comprising the remainder.
  3. **The Git Impedance Mismatch:** Demonstrates that traditional line-based Git version control systems suffer from an "impedance mismatch" when applied to promptware. Because natural language prompts lack static compilation checks or formal interface definitions, commit diffs fail to capture whether a textual modification alters underlying operational semantics or breaks downstream parser assumptions.
  4. **Prevalence of "Chaos and Duplication":** Identifies widespread maintenance deficits, including severe internal and external prompt duplication across repositories (mirroring copy-paste bugs in traditional software), volatile formatting variations, grammatical inconsistencies, and an acute absence of quality-assurance gating.
  5. **Call for Automated Prompt CI/CD Quality Gates:** Recommends establishing structured prompt repositories with standardized semantic versioning, automated pull-request linters, and continuous integration (CI/CD) validation harnesses to catch regressions before deployment.
* **Exact Connection to PromptSemVer:**
  * **Empirical Grounding for RQ1 and RQ2 Corpus Curation (Section 7.2):** Li et al. provide empirical justification for PromptSemVer's dataset construction pipeline. Their analysis of 24,800 prompt assets across 92 repositories establishes that real-world prompts are predominantly stored in external Markdown and structured text files. In Section 7.2, we model our MSR crawler after their inclusion criteria, designing our AST and markdown-block parsers to extract prompt templates from production repositories.
  * **Direct Motivation for PromptSemVer's Dual Contract:** Li et al.'s findings that developers suffer from unstructured prompt churn and lack automated validation tools directly support the need for PromptSemVer. Part A (`PromptABI`) provides the formal schema and parameter linter called for by Li et al., resolving the Git impedance mismatch by verifying interface contracts at commit time in $\mathcal{O}(1)$ time. Part B provides the continuous behavioral regression gate that prevents prompt degradation.

---

### Paper 2: RECAP: Regression Evaluation for Continual Adaptation of Prompts
* **Authors:** Harsh Deshpande, Kushal Chawla, Sangwoo Cho, William Campbell, Sambit Sahu (Capital One)
* **Year:** 2026
* **Venue:** *Proceedings of the 2026 Conference on Empirical Methods in Natural Language Processing (EMNLP 2026)* / *arXiv preprint arXiv:2606.06698 [cs.CL]*
* **Link / DOI:** [arXiv:2606.06698](https://arxiv.org/abs/2606.06698)
* **Key Findings:**
  1. **Dynamic Continual Constraint Benchmark:** Introduces **RECAP**, a dedicated evaluation framework and benchmark designed to assess prompt regression when Large Language Model systems adapt to continuously shifting operational constraints (e.g., enterprise policy updates, compliance rules, domain constraints).
  2. **Typed Constraint Evolution Operations:** Models prompt modifications via three primitive constraint operations:
     * `ADD`: Introducing a new behavioral constraint or instruction;
     * `EDIT`: Modifying the threshold, condition, or parameters of an existing constraint;
     * `DELETE`: Removing an obsolete constraint.
  3. **Proactive Adapt-Then-Test Protocol:** Enforces an evaluation protocol where prompt adaptation methods receive only the updated constraint specification and must generalize immediately to unseen test inputs without reactive test-time trial-and-error feedback.
  4. **Quantification of "Collateral Damage" and Regression:** Formalizes critical continual evaluation metrics:
     * *Constraint Satisfaction Rate (SAT):* Overall compliance across active constraints;
     * *Collateral Damage (CD):* The rate at which adapting to a new or modified constraint induces silent performance drops on existing, unmodified constraints;
     * *Peak Forgetting (PF):* Degradation in executing prior capabilities;
     * *Edit Switch & Unlearning Fidelity:* Efficiency in obeying modified rules while purging deprecated behaviors.
  5. **Fragility of Prompt Optimization:** Empirically demonstrates across multiple frontier LLMs that popular prompt-adaptation strategies (including few-shot in-context learning, cheat-sheets, and optimization algorithms like MIPROv2 and ACE) frequently suffer severe collateral regressions, failing to balance new constraints against existing invariants.
* **Exact Connection to PromptSemVer:**
  * **Operational Mapping of Prompt Mutations (RQ2 & RQ3):** RECAP's typed operations (`ADD`, `EDIT`, `DELETE`) map directly onto PromptSemVer's architectural taxonomy:
    * `ADD` an input/output constraint $\implies$ Part A `PromptABI` subtyping (covariant on outputs, contravariant on inputs) and Part B capability expansion (`MINOR`);
    * `EDIT` instruction wording or thresholds $\implies$ Part B paired non-inferiority testing across equivalence margins ($\tau_p, \tau_m$);
    * `DELETE` an input variable or output label $\implies$ Immediate static `MAJOR` break.
  * **Empirical Metric Alignment with Discordant Failures:** RECAP's "Collateral Damage" metric is mathematically isomorphic to PromptSemVer's count of discordant failures ($c = \sum \mathbb{I}(\mathcal{P}_{\text{old}}=1 \wedge \mathcal{P}_{\text{new}}=0)$). In Section 7, we incorporate RECAP constraint streams into our empirical evaluation testbed, demonstrating that PromptSemVer's paired non-inferiority test ($\hat{d} = (b-c)/n$) and sample-size power gate ($n \ge n_{\text{needed}}$) rigorously detect and intercept RECAP-style collateral damage that unpowered testing overlooks.

---

### Paper 3: Reliability without Validity: A Systematic, Large-Scale Evaluation of LLM-as-a-Judge Models Across Agreement, Consistency, and Bias
* **Authors:** Justin D. Norman, Michael U. Rivera, D. Alex Hughes (UC Berkeley)
* **Year:** 2026
* **Venue:** *arXiv preprint arXiv:2606.19544 [cs.CL]*
* **Link / DOI:** [arXiv:2606.19544](https://arxiv.org/abs/2606.19544)
* **Key Findings:**
  1. **Audit of LLM-as-a-Judge Reliability:** Conducts a massive systematic audit of automated model evaluation across 21 judge models from 9 providers, analyzing approximately 541,000 discrete judgments across standard benchmarks (e.g., MT-Bench, JudgeBench, RewardBench).
  2. **The Phenomenon of "Kappa Deflation":** Demonstrates that conventional reporting of raw percentage agreement or exact-match accuracy systematically and deceptively inflates perceived evaluator performance. Across evaluated benchmarks, recalculating agreement using chance-corrected metrics—specifically Cohen's kappa ($\kappa$)—reveals a drastic drop of **33 to 41 percentage points**. Raw agreement masks substantial random chance agreement, especially in skewed or unbalanced classification distributions.
  3. **The Consistency-Bias Paradox:** Uncovers that high test-retest consistency (deterministic replicability) does not imply validity. Judge models can be exceptionally consistent in their repeated decisions while simultaneously suffering from extreme position bias, length bias, or self-enhancement bias.
  4. **Minimum Viable Validation Protocol (MVVP):** Establishes an empirical standard for validating evaluators prior to deployment:
     * Mandate chance-corrected metrics (Cohen's $\kappa$ for nominal labels, quadratic weighted $\kappa_w$ or Krippendorff's $\alpha$ for ordinal categories);
     * Explicitly model and report tie rates and marginal distributions;
     * Separate deterministic protocol artifacts (e.g., regex filters) from semantic discriminative power.
* **Exact Connection to PromptSemVer:**
  * **Methodological Foundation for Expert Ground Truth (Section 7.3):** Norman et al.'s findings provide decisive justification for PromptSemVer's inter-rater reliability protocol. We reject raw percentage agreement as an evaluation metric for RQ1, RQ2, and RQ4 due to kappa deflation. Instead, we adhere to the MVVP, formulating both unweighted Cohen's $\kappa$ and quadratic weighted kappa ($\kappa_w$) with Landis-Koch thresholds.
  * **Auditing Automated Quality Gates:** In Section 7.5, when PromptSemVer's automated verdicts ($v_{\text{cert}}$) are evaluated against human expert consensus ($y^*$), we explicitly measure the Kappa Deflation Index ($\Delta \kappa = \text{Accuracy} - \kappa$) to ensure that our reported diagnostic accuracy reflects true semantic discrimination rather than marginal class imbalance.

---

## 2. Synthesis & Connection to Empirical Study Design (RQ1–RQ4)

The integration of these three papers elevates Section 7 from a conceptual study plan into an empirically rigorous, reproducible, and state-of-the-art software engineering evaluation methodology:

| Research Question | Evaluated Metric & Hypotheses | Methodological Grounding & Newly Integrated Literature |
| :--- | :--- | :--- |
| **RQ1: Developer Practice vs. Expert Ground Truth** | Frequency of silent breaking changes (under-bumping); Inter-rater reliability ($\kappa_{\text{dev}}, \kappa_{w, \text{dev}}$). | **Li et al. (IEEE Software 2026):** MSR corpus of 24,800 prompts across 92 GitHub repos, documenting the Git impedance mismatch and lack of SemVer discipline. **Norman et al. (2026):** Chance-corrected MVVP audit preventing kappa deflation. |
| **RQ2: Dual-Contract Accuracy & PromptABI Ablation** | Precision, Recall, Macro-$F_1$, quadratic $\kappa_w$; Compute cost reduction ($\Delta \text{Cost}$) from Stage 1 $\mathcal{O}(1)$ static subtyping. | **Deshpande et al. (EMNLP 2026):** RECAP typed operations (`ADD`, `EDIT`, `DELETE`) evaluated against Part A subtyping. **Ronanki et al. (CAIN 2024):** Prompt smell taxonomy and desirability dimensions (Accuracy, Format, Relevance). |
| **RQ3: Sample Size Dynamics & Power Gate Viability** | Empirical power curves ($1-\beta$) vs. sample size $n \in [50, 5000]$; Power gate suppression rate; Collateral damage detection. | **Deshpande et al. (EMNLP 2026):** RECAP collateral damage benchmarking mapped to discordant regressions ($c$). Connor (1987), Newcombe (1998), `promptsemver_poc.py`: Demonstrates underpowered failure at $n=100$ vs. certified stability at $n \ge n_{\text{needed}}$. |
| **RQ4: Model-Relativity & Cross-Model Transferability** | Cross-model concordance matrix ($\kappa_{\text{cross-model}}$); Model Drifting regression rate ($\text{Rate}_{\text{drift}}$) across GPT-4o, Claude 3.5 Sonnet, Llama-3-70B. | **Wang et al. (arXiv 2025):** Model Drifting and cross-model prompt fragility. Validates why Part B behavioral contracts must remain pinned to a specific measurement context $\mathcal{M}$. |

This literature synthesis equips Section 7 with real-world repository mining standards, dynamic constraint evolution benchmarks, and chance-corrected evaluation protocols.
