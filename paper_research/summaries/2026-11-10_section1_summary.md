# Daily Literature Summary: 2026-11-10

**Target Paper Section:** Section 1: Introduction & Problem Statement  
**Theme:** Prompt engineering maintenance, prompt versioning challenges, fragility of natural-language software artifacts, PromptOps, and Promptware Engineering.

---

## 1. Researched Academic Papers

### Paper 1: Prompting in the Wild: An Empirical Study of Prompt Evolution in Software Repositories
* **Authors:** Mahan Tafreshipour, Aaron Imani, Eric Huang, Eduardo Santiago de Almeida, Thomas Zimmermann, Iftekhar Ahmed
* **Year:** 2025
* **Venue:** Proceedings of the 2025 IEEE/ACM 22nd International Conference on Mining Software Repositories (MSR 2025)
* **Link / DOI:** [arXiv:2410.15582](https://arxiv.org/abs/2410.15582) / [DOI: 10.1145/3715278.3715303](https://doi.org/10.1145/3715278.3715303)
* **Key Findings:**
  1. Conducted the first large-scale empirical investigation of prompt evolution in open-source software, analyzing 1,262 prompt changes across 243 real-world GitHub repositories.
  2. Uncovered a stark documentation and traceability gap: **only 21.9% of prompt modifications are explicitly documented** in repository commit messages, with the vast majority performed ad-hoc during feature implementation.
  3. Revealed that developers evolve prompts primarily through incremental textual modifications and localized additions rather than architectural rewrites. However, these subtle edits routinely introduce severe logical inconsistencies and unintended behavioral regressions.
  4. Demonstrated that developers experience frequent misalignment between their modification intent and the downstream LLM execution outcome, directly attributable to the absence of automated prompt regression testing, type checks, or versioning infrastructure.
* **Exact Connection to PromptSemVer:**
  * **Empirical Grounding for Section 1:** Provides direct quantitative evidence for PromptSemVer's core premise: prompt versioning in production is an ungrounded guess. The fact that 78.1% of prompt changes are undocumented in commit logs underscores that natural-language artifacts operate without the formal change-impact analysis standard in software engineering.
  * **Connection to Part A (`PromptABI`):** Tafreshipour et al. show that developers frequently rename or drop expected output fields and input parameters in prompt strings without realizing it breaks downstream callers. PromptSemVer's decidable `PromptABI` catches such interface breaks at zero model cost.
  * **Connection to Part B (Behavioural Contract):** The authors emphasize the widespread misalignment between developer intent and LLM execution. PromptSemVer's paired non-inferiority testing and power gating provide the exact formal validation harness their findings demand.

---

### Paper 2: Promptware Engineering: Software Engineering for Prompt-Enabled Systems
* **Authors:** Zhenpeng Chen, Chong Wang, Weisong Sun, Xuanzhe Liu, Jie M. Zhang, Yang Liu
* **Year:** 2025
* **Venue:** arXiv preprint
* **Link / DOI:** [arXiv:2503.02400](https://arxiv.org/abs/2503.02400)
* **Key Findings:**
  1. Formalizes the concept of **promptware**—a software paradigm where natural language prompts act as first-class software artifacts and primary programming interfaces governing foundation models.
  2. Diagnoses the **"Promptware Crisis"**: prompt engineering relies overwhelmingly on ad-hoc trial-and-error, lacking formal syntax, static analysis, structured regression verification, and lifecycle management.
  3. Argues that traditional Software Engineering (SE) disciplines—specifically requirements engineering, architecture, version control, testing, debugging, and continuous integration/continuous deployment (CI/CD)—must be systematically redesigned to accommodate the probabilistic, stochastic nature of LLM runtimes.
  4. Highlights the challenge of managing technical debt and contract maintenance when instructions execute on non-deterministic neural interpreters rather than deterministic compilers.
* **Exact Connection to PromptSemVer:**
  * **Theoretical Foundation for PromptSemVer:** Chen et al. articulate the conceptual foundation that prompts are functional code executing on probabilistic runtimes. PromptSemVer directly answers their call for adapting SE versioning and testing to promptware.
  * **Decidable Interface vs. Statistical Behavior:** Chen et al. note that traditional static type systems fail on natural language. PromptSemVer solves this dilemma by splitting the contract: isolating the deterministic, decidable interface contract (`PromptABI` contravariance and covariance) from the probabilistic, non-deterministic behavioral changes that require statistical estimation.
  * **Integration into CI/CD Gates:** Chen et al. advocate for automated prompt lifecycle gates. PromptSemVer implements this through its dual-gate verification pipeline, rejecting PRs that fail either the ABI check or the statistical power/non-inferiority gate.

---

### Paper 3: Prompts as Software Engineering Artifacts: A Research Agenda and Preliminary Findings
* **Authors:** Hugo Villamizar, Jannik Fischbach, Alexander Korn, Andreas Vogelsang, Daniel Méndez
* **Year:** 2025
* **Venue:** arXiv preprint
* **Link / DOI:** [arXiv:2509.17548](https://arxiv.org/abs/2509.17548)
* **Key Findings:**
  1. Explores through an empirical survey of 74 software engineering practitioners across six countries how prompts are constructed, maintained, and governed in industry.
  2. Confirms that prompt management is almost entirely ad-hoc, individualistic, and trial-and-error driven, with negligible reuse across teams and virtually no formal versioning standards.
  3. Positions prompts as formal software engineering artifacts that encapsulate architectural design decisions and requirements, arguing that the lack of prompt versioning constitutes severe hidden technical debt.
* **Exact Connection to PromptSemVer:**
  * Validates the industry need for PromptSemVer's semantic guarantees. Practitioners cannot currently treat prompt updates as trustworthy semantic version increments (`PATCH`, `MINOR`, `MAJOR`) because prompt changes lack formal operational semantics. PromptSemVer supplies the missing formal specification and verification tooling.

---

## 2. Synthesis & Integration Strategy for Section 1

1. **The Modern Software Dilemma:** Frame prompts not as ephemeral strings, but as critical, mission-critical production dependencies operating as software interfaces (*promptware* as coined by Chen et al., 2025).
2. **The Fragility & Versioning Vacuum:** Ground the problem statement using the empirical findings of Tafreshipour et al. (2025) and Villamizar et al. (2025)—showing that over 78% of prompt modifications go undocumented, and natural language edits cause silent breaking changes that elude traditional compilers and linters.
3. **The Core Conceptual Breakthrough of PromptSemVer:**
   - Deconstruct "breaking change" into a two-fold contract:
     - **Part A (`PromptABI`):** A decidable, compiler-free interface contract governing input parameters (contravariant), output labels/schemas (covariant), tool invocations, and runtime constraints. Decided at commit time with zero LLM inference calls.
     - **Part B (Statistical Behavioural Contract):** A model-relative, statistically certified quality guarantee evaluated under a pinned measurement context $\mathcal{M} = \langle \text{model}, \text{params}, \mathcal{D}_{\text{eval}}, \pi_{\text{seed}} \rangle$, employing paired non-inferiority margins ($\tau_p, \tau_m$), replicate discordance noise floors ($p_{\text{floor}}$), and a formal sample-size power gate.
4. **Research Questions (RQ1–RQ4):** Formulate the overarching research questions guiding the manuscript, spanning empirical repository analysis, ABI check coverage, eval suite power requirements, and cross-model stability.
