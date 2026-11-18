# Daily Literature Summary: 2026-11-10 (Day 7)

**Target Paper Section:** Section 7: Empirical Study Design (RQ1–RQ4) & Methodology  
**Theme:** Mining software repositories (MSR) for prompt evolution, inter-rater reliability (Cohen's $\kappa$), ground-truth annotation rubrics, prompt smells and technical debt, sample size power dynamics, and cross-model transferability / model drifting.  
*(Note: Prior daily literature summaries covering Sections 1–6 are archived in [`2026-11-10_section1_summary.md`](file:///Users/chokshi/Documents/Archon/paper_research/summaries/2026-11-10_section1_summary.md) through [`2026-11-10_section6_summary.md`](file:///Users/chokshi/Documents/Archon/paper_research/summaries/2026-11-10_section6_summary.md)).*

---

## 1. Researched Academic Papers

### Paper 1: PromptDebt: A Comprehensive Study of Technical Debt Across LLM Projects
* **Authors:** Ahmed Aljohani, Hyunsook Do
* **Year:** 2025
* **Venue:** *Proceedings of the 29th International Conference on Evaluation and Assessment in Software Engineering (EASE 2025)*, pp. 1–10
* **Link / DOI:** [arXiv:2509.20497](https://arxiv.org/abs/2509.20497) / [Researchr](https://researchr.org/publication/aljohani-ease-2025)
* **Key Findings:**
  1. Conducted the first large-scale empirical study of Self-Admitted Technical Debt (SATD) across open-source Large Language Model (LLM)-integrated software projects, parsing and analyzing 93,142 Python source files across diverse GitHub repositories.
  2. Discovered that **prompt design is the single largest contributor to LLM-specific technical debt**, accounting for 6.61% of all documented AI-related SATD instances—exceeding hyperparameter tuning, model configuration, and pipeline infrastructure debt.
  3. Identified the specific prompting paradigms that accumulate the highest concentration of technical debt: **instruction-based prompts (38.60%)** and **few-shot demonstration prompts (18.13%)** together represent more than 56% of prompt-related technical debt.
  4. Highlighted that developers explicitly self-admit severe maintainability issues, formatting fragilities, and regression fears in their code comments, repeatedly noting that minor textual modifications to system prompts break downstream parsers or induce silent behavioral degradations. The study demonstrated an acute absence of automated regression testing and versioning tools tailored for prompt maintenance.
* **Exact Connection to PromptSemVer:**
  * **Empirical Grounding for RQ1 and RQ2 (MSR Corpus Mining):** Aljohani and Do provide empirical validation for PromptSemVer's problem formulation. Their corpus of 93,142 files demonstrates that prompt engineering in production repositories is overwhelmed by "prompt debt" arising from informal, unverified prompt mutations. In Section 7, we leverage their mining taxonomy and repository selection criteria to assemble our empirical evaluation corpus of prompt revision pairs $\langle \mathcal{P}_t, \mathcal{P}_{t+1} \rangle$.
  * **Justification for the Dual Contract:** Aljohani and Do's observation that instruction and few-shot prompt mutations trigger unexpected parser crashes aligns directly with PromptSemVer's Part A (`PromptABI`): static schema verification immediately catches breaking parameter and output changes without requiring LLM inference. Furthermore, their findings regarding behavioral degradation justify Part B: statistical non-inferiority testing provides the empirical safety net missing in current developer workflows.

---

### Paper 2: PromptBridge: Cross-Model Prompt Transfer for Large Language Models
* **Authors:** Yaxuan Wang, Quan Liu, Zhenting Wang, Zichao Li, Wei Wei, Yang Liu, Yujia Bao
* **Year:** 2025
* **Venue:** *arXiv preprint arXiv:2512.01420* (2025) / *Conference on Language Modeling (CoLM)*
* **Link / DOI:** [arXiv:2512.01420](https://arxiv.org/abs/2512.01420) / [OpenReview](https://openreview.net/forum?id=map-rpe-promptbridge)
* **Key Findings:**
  1. Formally conceptualized and empirically investigated **Model Drifting**: the steep performance degradation that occurs when a prompt engineered and optimized for a source foundation model ($\mathcal{M}_{\text{source}}$) is directly deployed on a different target foundation model ($\mathcal{M}_{\text{target}}$).
  2. Demonstrated across standard single-agent and complex multi-agent benchmarks (including SWE-bench, Terminal-Bench, and reasoning suites) that natural language prompts are inherently model-sensitive. Prompts implicitly exploit specific tokenizer representations, instruction-following nuances, attention hierarchies, and safety alignment profiles of the originating model family.
  3. Showed that naive cross-model prompt reuse causes catastrophic accuracy drops, proving that prompt efficacy cannot be treated as an invariant, model-agnostic property.
  4. Proposed *PromptBridge*, a training-free framework utilizing Model-Adaptive Reflective Prompt Evolution (MAP-RPE) and cross-model alignment mappings to bridge the architectural gap between foundation models without full re-engineering.
* **Exact Connection to PromptSemVer:**
  * **Theoretical and Empirical Foundation for RQ4 (Model-Relativity):** Wang et al.'s findings on Model Drifting provide direct empirical proof for PromptSemVer's core axiom: **behavioural prompt semantic versioning is strictly model-relative**. 
  * In Section 4 and Section 7 (RQ4), PromptSemVer formalizes that Part B behavioural certification is valid only under a pinned measurement context $\mathcal{M} = \langle \mathcal{M}_{\text{model}}, \mathbf{\theta}_{\text{dec}}, \mathcal{D}_{\text{eval}}, \pi_{\text{seed}} \rangle$. Wang et al. prove why any attempt to assign a universal, model-agnostic SemVer bump (e.g., asserting that prompt edit $E_2$ is globally a `PATCH` across all LLMs) is mathematically and empirically flawed. Section 7's cross-model evaluation matrix (GPT-4o, Claude 3.5 Sonnet, Llama-3-70B) directly operationalizes this concept to quantify cross-model certification concordance ($\kappa_{\text{cross-model}}$).

---

### Paper 3: Prompt Smells: An Omen for Undesirable Generative AI Outputs
* **Authors:** Krishna Ronanki, Beatriz Cabrero-Daniel, Christian Berger
* **Year:** 2024
* **Venue:** *Proceedings of the 2024 IEEE/ACM 3rd International Conference on AI Engineering – Software Engineering for AI (CAIN 2024)*, pp. 123–133
* **Link / DOI:** [arXiv:2401.12611](https://arxiv.org/abs/2401.12611) / [DOI: 10.1145/3644815.3644954](https://doi.org/10.1145/3644815.3644954)
* **Key Findings:**
  1. Adapted the foundational software engineering concept of "code smells" to prompt engineering, defining **prompt smells** as surface-level syntactic, semantic, or structural anti-patterns in prompt formulations that serve as early indicators ("omens") of undesirable LLM outputs.
  2. Established a systematic taxonomy of prompt smells, classifying them across structural clarity, ambiguity, role confusion, instruction redundancy, and constraint contradiction.
  3. Formalized the core dimensions of "desirable" Generative AI outputs: **Accuracy** (task correctness), **Format Adherence** (schema and constraint compliance), and **Relevance** (semantic alignment without tangential output drift).
  4. Demonstrated that while prompt smells do not trigger immediate compiler syntax errors, their presence dramatically increases the probability of non-deterministic runtime failures and downstream application breakage.
* **Exact Connection to PromptSemVer:**
  * **Ground-Truth Expert Annotation Rubric (Section 7.3):** Ronanki et al.'s prompt smell taxonomy and desirability dimensions provide the objective criteria required for our multi-expert annotation protocol. When annotators evaluate whether a historical prompt commit represents a cosmetic refactoring (`PATCH`), capability extension (`MINOR`), or breaking degradation (`MAJOR`), they reference Ronanki et al.'s dimensions to determine whether the prompt edit resolved cosmetic smells without altering invariants or introduced semantic contradictions.
  * **Connection to PromptABI and Behavioral Testing:** Prompt smells that violate format adherence directly map to Part A (`PromptABI`) violations, whereas smells that degrade accuracy or domain relevance are captured by Part B paired statistical non-inferiority testing.

---

### Methodological Foundation: Inter-Rater Reliability in Empirical Software Engineering
* **Foundational Works:** 
  1. Jacob Cohen. 1960. *A Coefficient of Agreement for Nominal Scales*. Educational and Psychological Measurement 20, 1 (1960), 37–46. [DOI: 10.1177/001316446002000104](https://doi.org/10.1177/001316446002000104)
  2. J. Richard Landis and Gary G. Koch. 1977. *The Measurement of Observer Agreement for Categorical Data*. Biometrics 33, 1 (1977), 159–174. [DOI: 10.2307/2529310](https://doi.org/10.2307/2529310)
* **Application to PromptSemVer RQ1 & RQ2:**
  Cohen's $\kappa$ and quadratic weighted $\kappa_w$ provide the statistical foundation for assessing inter-rater agreement between independent software engineering annotators and between PromptSemVer's automated verdicts and human expert consensus. Because semantic versioning categories possess an intrinsic ordinality ($\text{PATCH} < \text{MINOR} < \text{MAJOR}$), quadratic weighting penalizes severe discrepancies (e.g., misclassifying a `MAJOR` breaking change as a `PATCH`) far more heavily than adjacent differences, ensuring robust methodological calibration.

---

## 2. Synthesis & Connection to Empirical Study Design (RQ1–RQ4)

Section 7 translates the theoretical and architectural mechanisms of PromptSemVer into a rigorous empirical evaluation methodology designed to answer four core research questions:

| Research Question | Core Metric / Focus | Literature & Methodology Grounding |
| :--- | :--- | :--- |
| **RQ1: Developer Practice vs. Expert Ground Truth** | Frequency of SemVer violations; Inter-rater agreement (Cohen's $\kappa$) between declared git tags and expert consensus. | Aljohani & Do (EASE 2025), Tafreshipour et al. (MSR 2025), Cohen (1960). MSR corpus of 450 prompt revision pairs across production GitHub projects. |
| **RQ2: PromptSemVer Accuracy & PromptABI Ablation** | Multi-class classification metrics (Precision, Recall, Macro-$F_1$); Proportion of `MAJOR` changes caught in Stage 1 ($\mathcal{O}(1)$, 0 model calls). | Ronanki et al. (CAIN 2024), Preston-Werner (2013). Ablation isolating Stage 1 decidable subtyping from Stage 2 paired statistical testing. |
| **RQ3: Sample Size Dynamics & Power Gate Viability** | Empirical power curves ($1-\beta$) as a function of sample size $n$, discordance $p_{\text{disc}}$, noise floor $p_{\text{floor}}$, and margin $\tau_p$. | Connor (Biometrics 1987), Newcombe (Stat Med 1998), `promptsemver_poc.py`. Demonstrates underpowered failure modes at $n=100$ vs. certified stability at $n \ge n_{\text{needed}}$. |
| **RQ4: Model-Relativity & Cross-Model Transferability** | Cross-model concordance $\kappa_{\text{cross-model}}$; Frequency of Model Drifting regressions across GPT-4o, Claude 3.5 Sonnet, and Llama-3-70B. | Wang et al. (arXiv 2025 / CoLM), Sclar et al. (ICLR 2024). Validates the necessity of the pinned measurement context $\mathcal{M}$. |

This literature review equips Section 7 with rigorous MSR mining standards, formal inter-annotator reliability metrics, and empirical grounding in state-of-the-art prompt evolution and cross-model transferability literature.
