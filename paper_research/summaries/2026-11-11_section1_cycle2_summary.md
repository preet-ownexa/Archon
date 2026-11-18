# Daily Literature Summary: 2026-11-11 (Cycle 2 — Day 1 Refinement)

**Target Paper Section:** Section 1: Introduction & Problem Statement (Deepened Literature Expansion & Empirical Refinement)  
**Theme:** Foundational Software Engineering for Foundation Models (SE4FM / FMware), Programmatic Prompting vs. Ad-Hoc Prompt Engineering, and In-IDE Structured Prompt Template Management and Versioning.  
*(Note: Initial cycle summaries covering Sections 1–8 are archived in [`2026-11-10_section1_summary.md`](file:///Users/chokshi/Documents/Archon/paper_research/summaries/2026-11-10_section1_summary.md) through [`2026-11-11_section8_summary.md`](file:///Users/chokshi/Documents/Archon/paper_research/summaries/2026-11-11_section8_summary.md)).*

---

## 1. Researched Academic Papers

### Paper 1: Rethinking Software Engineering in the Foundation Model Era: A Curated Catalogue of Challenges in the Development of Trustworthy FMware
* **Authors:** Ahmed E. Hassan, Dayi Lin, Gustavo A. Oliva, Zhen Ming (Jack) Jiang, Boyuan Chen, et al.
* **Year:** 2024
* **Venue:** *ACM International Conference on the Foundations of Software Engineering (FSE 2024)* / *arXiv preprint arXiv:2402.15943*
* **Link / DOI:** [arXiv:2402.15943](https://arxiv.org/abs/2402.15943)
* **Key Findings:**
  1. Defined **FMware (Software 3.0)** as software systems architected around Foundation Models (FMs/LLMs) as central functional components, marking a structural paradigm shift beyond *Codeware* (Software 1.0, deterministic source code) and *Neuralware* (Software 2.0, traditional machine learning models and dataset weights).
  2. Synthesized extensive industrial experience and academic literature to identify the three existential enterprise roadblocks to FMware adoption: **Low Productivity** (unstandardized workflows and primitive tooling), **High Risk** (probabilistic black-box behaviors, nondeterminism, and hallucinations), and **High Operational Cost** (API consumption and context inflation).
  3. Formulated a curated catalogue of ten canonical engineering challenges across the FMware lifecycle. Most notably, the authors identified:
     * **Challenge #2: Prompt Versioning and Management:** Prompts act as core software logic but are treated as volatile text, suffering from undocumented duplication, untracked provenance, and silent behavioral drift.
     * **Challenge #5: Non-Determinism and Regression Testing:** Traditional assertions expect deterministic outputs for given inputs; FMware lacks testing frameworks capable of distinguishing true regressions from intrinsic stochasticity.
  4. Concluded that traditional software engineering practices cannot be naïvely transplanted to FMware without creating new formal abstractions, contract-based specifications, and automated verification guardrails.
* **Exact Connection to PromptSemVer:**
  * **Grounding the Problem Statement (Section 1.1 & 1.2):** Hassan et al. provide the formal software engineering terminology (**FMware / Software 3.0**) that elevates PromptSemVer from an isolated prompt tool into a foundational contribution to Software Engineering for Foundation Models (SE4FM).
  * **Directly Resolving Challenges #2 and #5:** PromptSemVer directly solves Hassan et al.'s Challenge #2 and Challenge #5 in tandem: Part A (`PromptABI`) provides the formal versioning specification and syntactic contract, while Part B provides the paired statistical non-inferiority testing and power-gated regression testing engine that separates genuine behavioral regressions from intrinsic stochastic noise.

---

### Paper 2: From Prompt Engineering to Programmatic Prompting: Toward a Software Engineering Discipline for Large Language Models
* **Authors:** Sebastian Dingler
* **Year:** 2026
* **Venue:** *arXiv preprint arXiv:2611.09896* (cs.SE, November 2026)
* **Link / DOI:** [arXiv:2611.09896](https://arxiv.org/abs/2611.09896)
* **Key Findings:**
  1. Articulated the fundamental software engineering pathology of enterprise LLM adoption: treating prompt crafting as an exploratory, interactive Human-Computer Interaction (HCI) skill ("prompt engineering") rather than a formal software engineering discipline ("programmatic prompting").
  2. Showed that manual "vibe checks" on isolated sample outputs create massive, unmanaged **prompt debt**, non-reproducible evaluations, and systemic fragility in production systems.
  3. Formally conceptualized the prompt as a **behavioral interface** mediating between deterministic host software and probabilistic foundation models.
  4. Defined five load-bearing pillars of Programmatic Prompting:
     * *Pillar 1:* Prompts as first-class, version-controlled software artifacts.
     * *Pillar 2:* Explicit interface specifications and typed output contracts.
     * *Pillar 3:* Systematic composition across model invocations.
     * *Pillar 4:* Regression-driven evaluation loops over input distributions.
     * *Pillar 5:* Controlled versioning, operations, and evolution.
* **Exact Connection to PromptSemVer:**
  * **Conceptual Core of PromptSemVer (Section 1.3):** Dingler's distinction between interactive prompt crafting and programmatic prompting serves as the theoretical anchor for PromptSemVer's dual-contract architecture. 
  * **Operationalizing Pillars 2, 4, and 5:** While Dingler establishes the high-level conceptual pillars of programmatic prompting, PromptSemVer provides the first concrete, mathematical operationalization of those pillars:
    * *Pillar 2 (Explicit Contracts)* is operationalized by PromptSemVer's **Part A (`PromptABI`)**, formalizing contravariant input schemas $\mathcal{I}$, covariant output contracts $\mathcal{O}$, tool manifests $\mathcal{T}$, and execution constraints $\mathcal{C}$.
    * *Pillars 4 & 5 (Regression Loops & Versioning)* are operationalized by PromptSemVer's **Part B (Statistical Behavioural Contract)**, which establishes paired non-inferiority testing ($\hat{d} = (b-c)/n$), replicate discordance noise floors ($p_{\text{floor}}$), and automated power gating ($n \ge n_{\text{needed}}$).

---

### Paper 3: Prompt-with-Me: in-IDE Structured Prompt Management for LLM-Driven Software Engineering
* **Authors:** Ziyou Li, Agnia Sergeyuk, Maliheh Izadi
* **Year:** 2025
* **Venue:** *IEEE/ACM International Conference on Automated Software Engineering (ASE 2025)* / *arXiv preprint arXiv:2509.17096*
* **Link / DOI:** [arXiv:2509.17096](https://arxiv.org/abs/2509.17096)
* **Key Findings:**
  1. Conducted an empirical taxonomy study across 1,100+ real-world software engineering prompts and an 11-developer user study, exposing that prompt management in industry is severely fragmented across scattered text files, transient scratchpads, and hardcoded string literals embedded directly inside source code.
  2. Implemented *Prompt-with-Me*, an IDE-native prompt management infrastructure (JetBrains IDE plugin) that treats prompts as persistent, structured software entities within the developer's everyday workflow.
  3. Introduced automated parameterization and template extraction: automatically identifying prompt duplicates and clustering prompt templates based on semantic similarity ($\ge 70\%$) with explicit input variable slots.
  4. Demonstrated that structuring prompts into typed templates reduces developer cognitive load and enhances maintainability. However, the authors explicitly noted a major open limitation: while IDEs can catalog and parameterize prompt templates, they possess no formal compatibility semantics or automated versioning gates to verify whether template modifications preserve backward compatibility across software releases.
* **Exact Connection to PromptSemVer:**
  * **PromptABI Input/Output Contracts (Section 1.3, Part A):** Li et al. provide direct empirical validation from developer workflows that prompts must be extracted from raw strings into structured, parameterized templates with explicit variable bindings. This matches `PromptABI`'s formal specification of input parameters $\mathcal{I} = \{(x_i, T_i, \text{req}_i)\}$.
  * **Filling the IDE Compatibility Void:** PromptSemVer directly supplies the missing mathematical and operational layer identified in Li et al.'s work: by enforcing variance rules on input variables and output labels, PromptSemVer allows IDE-native tools like Prompt-with-Me to provide real-time, compile-time breaking change detection (`MAJOR` bump notifications) whenever a developer alters a prompt template's parameters or expected response schemas.

---

## 2. Synthesis & Integration Matrix for Section 1

| Dimension | Hassan et al. (FSE 2024) \cite{hassan2024rethinking} | Dingler (arXiv 2026) \cite{dingler2026programmatic} | Li et al. (ASE 2025) \cite{li2025promptwithme} | PromptSemVer Integration (Section 1) |
| :--- | :--- | :--- | :--- | :--- |
| **Systemic Framing** | FMware (Software 3.0); catalogues 10 core challenges in trustworthy FM development. | Programmatic Prompting vs. ad-hoc exploratory prompt engineering. | IDE-native structured prompt templates vs. ad-hoc text fragments. | Establishes prompts as critical FMware behavioral interfaces requiring programmatic versioning. |
| **Interface / ABI Problem** | Challenge #2: Prompts lack versioning, provenance, and structured interfaces. | Pillar 2: Requires explicit specifications and typed output contracts. | Extracts structured prompt templates with typed input variable bindings. | Solved via **Part A (`PromptABI`)**: Decidable input/output/tool variance checked in $\mathcal{O}(1)$ time. |
| **Regression / Behaviour Problem** | Challenge #5: Non-determinism renders conventional deterministic testing useless. | Pillar 4: Requires distribution-grounded regression loops and evaluation suites. | Lacks statistical testing to verify whether prompt edits cause downstream regressions. | Solved via **Part B (Behavioural Contract)**: Paired McNemar non-inferiority + automated power gating. |
| **Empirical Validation** | Identifies productivity/risk roadblocks across enterprise systems. | Identifies "prompt debt" and failure of ungrounded "vibe checks". | Evaluates 1,100+ SE prompts; proves need for structured templates. | Validated via `promptsemver_poc.py` (E1–E4 across $n=100$ vs $n=3000$) and MSR prompt evolution mining. |
