# Daily Literature Summary: 2026-11-10 (Day 4)

**Target Paper Section:** Section 4: The PromptSemVer Formalism: Part A (`PromptABI`) and Part B (Behavioural Contract)  
**Theme:** Type systems and schema contracts for LLM prompts, structured output guarantees, grammar-constrained decoding, and model-relative behavioral contracts.  
*(Note: Day 1's summary covering Section 1 is archived in [`2026-11-10_section1_summary.md`](file:///Users/chokshi/Documents/Archon/paper_research/summaries/2026-11-10_section1_summary.md); Day 2's summary covering Section 2 is archived in [`2026-11-10_section2_summary.md`](file:///Users/chokshi/Documents/Archon/paper_research/summaries/2026-11-10_section2_summary.md); Day 3's summary covering Section 3 is archived in [`2026-11-10_section3_summary.md`](file:///Users/chokshi/Documents/Archon/paper_research/summaries/2026-11-10_section3_summary.md)).*

---

## 1. Researched Academic Papers

### Paper 1: Prompting Is Programming: A Query Language for Large Language Models
* **Authors:** Luca Beurer-Kellner, Marc Fischer, Martin Vechev
* **Year:** 2023
* **Venue:** Proceedings of the ACM on Programming Languages (PACMPL), Vol. 7, No. PLDI, Article 148, pp. 1–24 (Presented at ACM SIGPLAN PLDI 2023)
* **Link / DOI:** [DOI: 10.1145/3591300](https://doi.org/10.1145/3591300) / [arXiv:2212.06094](https://arxiv.org/abs/2212.06094)
* **Key Findings:**
  1. Establishes the paradigm of **Language Model Programming (LMP)**: formalizing prompts not as passive textual strings, but as algorithmic programs that combine natural language templates, host-language control flow (Python loops, branches), and strict type/format constraints.
  2. Introduces **LMQL** (Language Model Query Language), a declarative programming language that enables developers to impose token-level type constraints (e.g., choice sets, regular expressions, integer ranges, type signatures) during generation rather than through post-hoc rejection sampling.
  3. Formulates a constraint-guided execution semantics: LMQL compiles high-level declarative constraints into dynamic token logit masks that guide decoding, guaranteeing that the model output satisfies syntactic and type specifications deterministically.
  4. Demonstrates that enforcing structured interface constraints at decoding time dramatically reduces computational waste, eliminates parsing failures in downstream applications, and cuts overall token consumption by up to 80%.
* **Exact Connection to PromptSemVer:**
  * **Foundational Basis for Prompts as Typed Callables:** Beurer-Kellner et al. provide direct programming-language validation for PromptSemVer's core thesis: prompts are typed software artifacts with explicit parameter bindings and output constraints.
  * **Connection to Part A (`PromptABI`):** LMQL models prompt execution with typed input parameters and constrained output choices. PromptSemVer builds upon this by elevating these properties into a first-class software interface tuple: $\mathcal{A} = \langle \mathcal{I}, \mathcal{O}, \mathcal{T}, \mathcal{C} \rangle$. While LMQL focuses on intra-query execution constraints, PromptSemVer formalizes *inter-version interface subtyping* (contravariance on inputs, covariance on outputs), allowing CI/CD pipelines to detect breaking structural changes at commit time with zero inference calls.
  * **Separation of Interface vs. Quality:** LMQL ensures syntactic validity (a response matches the required schema or label set), but it cannot guarantee that the response is semantically correct or of high quality. This fundamental distinction validates PromptSemVer's two-part architecture: `PromptABI` handles syntactic/schema decidability, while Part B statistically bounds semantic and behavioral drift.

---

### Paper 2: Type-Driven Prompt Programming: From Typed Interfaces to a Calculus of Constraints
* **Authors:** Abhijit Paul
* **Year:** 2025
* **Venue:** Proceedings of the 10th ACM SIGPLAN International Workshop on Type-Driven Development (TyDe 2025), co-located with ICFP 2025; arXiv:2508.12475 [cs.PL]
* **Link / DOI:** [arXiv:2508.12475](https://arxiv.org/abs/2508.12475)
* **Key Findings:**
  1. Conducts a comprehensive formal survey of 15 modern prompt programming frameworks (including DSPy, LMQL, Guidance, and TypeChat), proving that **type systems have become the foundational abstraction** for robust LLM-enabled software engineering.
  2. Proposes **$\lambda$-Prompt**, a dependently typed core lambda calculus with probabilistic refinements that formalizes prompt programs as typed functions mapping structured input terms to constrained output distributions.
  3. Formalizes an expressive **Catalog of 13 Constraints** ($C_1$ through $C_{13}$) across prompt interfaces, distinguishing between syntactic constraints (structural schemas, enums, regexes) and semantic/probabilistic constraints (latent assertions, confidence bounds, behavioral invariants).
  4. Establishes that while syntactic constraints are decidable and statically verifiable via standard type checking, semantic constraints over neural model outputs require runtime assertions or empirical testing, creating an architectural divide in prompt verification.
* **Exact Connection to PromptSemVer:**
  * **Direct Theoretical Support for Section 4:** Paul's formalization of $\lambda$-Prompt directly mirrors and justifies PromptSemVer's formal prompt representation: $P = \langle \mathcal{T}_{\text{body}}, \mathcal{A}, \mathcal{M}_{\text{spec}}, \mathcal{K} \rangle$.
  * **Decidability Boundary:** Paul explicitly proves that prompt constraints split cleanly into statically checkable type-theoretic rules (input/output signatures) and undecidable semantic properties. This is the exact theoretical justification for PromptSemVer's division between Part A (decidable `PromptABI`, evaluated in $\mathcal{O}(1)$ time without model calls) and Part B (model-relative behavioral estimation).
  * **Extending Type Theory to Versioning:** While Paul formalizes type checking for a *single* prompt program in isolation, PromptSemVer solves the open problem of **evolutionary subtyping**: establishing the formal variance rules ($P' \le_{\text{ABI}} P$) and the statistical non-inferiority margins required to determine if version $P'$ can safely substitute for version $P$ without breaking client systems.

---

### Paper 3: Efficient Guided Generation for Large Language Models
* **Authors:** Brandon T. Willard, Rémi Louf
* **Year:** 2023
* **Venue:** arXiv preprint arXiv:2307.09702 (Foundational paper behind the open-source *Outlines* engine)
* **Link / DOI:** [arXiv:2307.09702](https://arxiv.org/abs/2307.09702)
* **Key Findings:**
  1. Solves the computational bottleneck of guided generation by reformulating regular expression and context-free grammar (CFG) constraints as deterministic Finite-State Machines (FSMs) or Pushdown Automata (PDAs).
  2. Introduces an offline indexing scheme that maps the language model's tokenizer vocabulary directly to transitions in the constraint FSM. At each decoding step, the engine performs a constant-time lookup to mask non-conforming tokens, eliminating runtime parsing overhead.
  3. Proves that guided generation guarantees **100% syntactic schema conformance** (e.g., valid JSON conforming strictly to a Pydantic schema or TypeScript type) across all foundation models without requiring model fine-tuning or post-hoc validation loops.
* **Exact Connection to PromptSemVer:**
  * **Enabling Output Contract Formalism:** PromptSemVer's `PromptABI` output contract $\mathcal{O}$ assumes outputs conform to discrete label sets $\mathcal{L}$ or structured schemas $\mathcal{S}$. Willard & Louf provide the operational mechanism: modern enterprise LLM runtimes rely on guided generation (via Outlines, SGLang, or OpenAI/Anthropic structured outputs) to enforce schema compliance at generation time.
  * **Static Schema Diffing:** Because output schemas are formalized as FSMs/JSON schemas, PromptSemVer can perform static schema subtyping ($\mathcal{S}_{\text{new}} \sqsubseteq \mathcal{S}_{\text{old}}$) at PR review time. If an update removes a required JSON property or renames an enum variant (as in PoC Edit E1), PromptSemVer flags it as a `MAJOR` break immediately, knowing that guided generation downstream will reject or alter the caller's expected data layout.

---

### Paper 4: SGLang: Efficient Execution of Structured Language Model Programs
* **Authors:** Lianmin Zheng, Liangsheng Yin, Zhiqiang Xie, Chuyue Sun, Jeff Huang, Cody Hao Yu, Shiyi Cao, Christos Kozyrakis, Ion Stoica, Joseph E. Gonzalez, Clark Barrett, Ying Sheng
* **Year:** 2024
* **Venue:** Advances in Neural Information Processing Systems 37 (NeurIPS 2024); arXiv:2312.07104
* **Link / DOI:** [arXiv:2312.07104](https://arxiv.org/abs/2312.07104)
* **Key Findings:**
  1. Introduces SGLang, a domain-specific language (DSL) and high-performance runtime for programming complex, multi-call LLM applications (multi-agent workflows, branching reasoning trees, tool execution loops).
  2. Highlights that modern LLM systems are composed of interdependent prompt chains where structured outputs from upstream prompts serve as typed inputs to downstream prompts.
  3. Co-designs RadixAttention (KV cache sharing across prompt hierarchies) with compressed finite-state machines for rapid constrained decoding, demonstrating up to 6.4x speedup over vLLM.
* **Exact Connection to PromptSemVer:**
  * **Cascading Breakages in Enterprise Pipelines:** SGLang provides the empirical architecture for how prompts interact in production: chained pipelines where prompt $A$'s output is prompt $B$'s input. If prompt $A$'s output contract shifts, prompt $B$ fails catastrophically.
  * **Validation of Model-Relative Execution:** SGLang demonstrates that prompt execution is intimately tied to runtime KV cache states, decoding parameters, and model checkpoints. PromptSemVer formalizes this dependency through the Pinned Measurement Context $\mathcal{M}$, ensuring that prompt version certifications are mathematically bound to the specific model and runtime environment.

---

## 2. Synthesis & Methodological Integration for Section 4

The literature provides the exact theoretical and empirical grounding needed for Section 4 of `paper_draft.md`:

```
+-----------------------------------------------------------------------------------------------+
|                                    PROMPTSEMVER SPECIFICATION                                 |
|               P = < T_body, PromptABI(I, O, T_tools, C_model), M_spec, SHA-256(P) >           |
+---------------------------------------------------------------+-------------------------------+
                                                                |
                     +------------------------------------------+------------------------------------------+
                     |                                                                                     |
                     v                                                                                     v
  +-------------------------------------+                                       +-------------------------------------+
  |       PART A: PROMPTABI             |                                       |       PART B: BEHAVIOURAL CONTRACT   |
  | (Decidable, Compile-Time, 0 Calls)  |                                       | (Undecidable, Statistically Pinned) |
  +-------------------------------------+                                       +-------------------------------------+
  | Theoretical Grounding:              |                                       | Theoretical Grounding:              |
  |  - Paul (TyDe/ICFP 2025):           |                                       |  - Ma et al. (CAIN 2024):           |
  |    Lambda-Prompt typed interfaces   |                                       |    Model-prompt coupling            |
  |  - Beurer-Kellner et al. (PLDI 2023):|                                      |  - Atil et al. (arXiv 2024):        |
  |    LMQL input/output constraints    |                                       |    Replicate noise floor            |
  |  - Willard & Louf (arXiv 2023):     |                                       |  - Pinned Measurement Context:      |
  |    Outlines FSM schema decoding     |                                       |    M = < Model, Params, D, Seed >   |
  +-------------------------------------+                                       +-------------------------------------+
  | Variance Calculus:                  |                                       | Decision Function V(P_old, P_new, M)|
  |  - Inputs: Contravariant            |                                       |  - MAJOR: CI_hi < -tau_m            |
  |    (Preserve old, new must be opt)  |                                       |  - NOT CERTIFIED: CI_lo < -tau_m    |
  |  - Outputs: Covariant               |                                       |    (underpowered gate: n < n_need)  |
  |    (L_old subset of L_new)          |                                       |  - PATCH: CI inside [-tau_p, +tau_p]|
  |  - Tools: Subset preservation       |                                       |  - MINOR: CI_lo >= -tau_m,          |
  |  - Decision: abi_compatible(old,new)|                                       |    CI_hi > +tau_p                   |
  |    Break -> Immediate MAJOR         |                                       |                                     |
  +-------------------------------------+                                       +-------------------------------------+
```

### Direct Mapping to Proof-of-Concept Implementation (`promptsemver_poc.py`)

| PoC Entity / Function | Mathematical Notation in Section 4 | Theoretical Justification from Researched Literature |
| :--- | :--- | :--- |
| `class ABI` | $\mathcal{A} = \langle \mathcal{I}, \mathcal{O}, \mathcal{T}, \mathcal{C} \rangle$ | Paul (TyDe 2025) $\lambda$-Prompt typed interface specification; Beurer-Kellner et al. (PLDI 2023) |
| `abi_compatible(old, new)` | $\mathcal{A}_{\text{new}} \sqsubseteq_{\text{ABI}} \mathcal{A}_{\text{old}}$ | Findler & Felleisen (ICFP 2002) contract variance; Liskov & Wing (TOPLAS 1994) behavioral subtyping |
| `run_model(pv, diff, seed)` | Empirical oracle $\mathcal{S}_{\mathbf{M},\mathbf{\theta}}(P, x_i)$ | Willard & Louf (2023) FSM-guided generation; Zheng et al. (NeurIPS 2024) SGLang runtime |
| `noise_floor_disc` ($p_{\text{floor}}$) | $p_{\text{disc, floor}} = \mathbb{E}[\mathbf{1}\{y^{(1)} \neq y^{(2)}\}]$ | Atil et al. (arXiv 2024) $T=0$ non-associative FP16 GPU nondeterminism |
| `certify(old, new, diff, ...)` | $\mathcal{V}(P_{\text{old}}, P_{\text{new}}, \mathcal{M})$ | Unified PromptSemVer Decision Function over equivalence and non-inferiority margins |
| Edit E1 (Label rename) | $\mathcal{L}_{\text{old}} \not\subseteq \mathcal{L}_{\text{new}} \implies \text{MAJOR}$ | Static schema subtyping violation; caught at commit time with 0 model calls |
| Edit E2 (Rewording) | $\text{CI} \subseteq [-\tau_p, +\tau_p] \implies \text{PATCH}$ | Equivalence testing ($n=3000$ resolves underpowered $n=100$) |
| Edit E3 (Label add + skill) | $\text{CI}_{\text{lo}} \ge -\tau_m \land \text{CI}_{\text{hi}} > \tau_p \implies \text{MINOR}$ | Covariant output expansion ($\mathcal{L}_{\text{old}} \subset \mathcal{L}_{\text{new}}$) + non-inferiority |
| Edit E4 (Harmful edit) | $\text{CI}_{\text{hi}} < -\tau_m \implies \text{MAJOR}$ | Statistically certified behavioral regression |
